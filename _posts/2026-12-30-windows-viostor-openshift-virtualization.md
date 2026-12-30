---
title: "Before You Blame the SAN, Check Your Windows VirtIO Driver"
description: "Check VioStor on a Windows VM in OpenShift Virtualization, then use DiskSpd to see whether the guest driver is limiting concurrent disk I/O."
categories: [OpenShift, Virtualization]
tags: [openshift-virtualization, windows, virtio, storage, performance, vmware]
permalink: /posts/windows-viostor-openshift-virtualization/
youtube_short: "H6Zw9F1l56M"
social_title: |-
  Before you blame the SAN,
  check the Windows driver
social_label: OpenShift Virtualization
social_subtitle: VioStor · DiskSpd · SQL Server
---

In a migration rehearsal from VMware to OpenShift Virtualization, the SQL Server team times how long it takes to open an order. With one user, the response time is unchanged. At 40 concurrent users, the order desk starts waiting. The storage team pulls up the array dashboard and asks why the VM is sending so little work.

**Before I'd ask for a faster storage tier, I'd check how many requests the Windows guest can keep in flight.** An idle array has little to say about requests that haven't reached it.

> These views are my own and do not necessarily represent Red Hat. The order desk is a worked example. The published measurements are Red Hat's. The DiskSpd exercise below is how I'd test a customer's VM in a lab.
{: .prompt-info }

## What 20 outstanding requests can cost you

On December 14, 2026, Martin Necas [published Red Hat's investigation of Windows disk performance](https://developers.redhat.com/articles/2026/12/14/windows-virtio-blk-performance-improvements-in-openshift-virtualization). In the example, a four-vCPU guest had four virtual queues with 256 slots apiece. Windows StorPort was working with a default of roughly 20 outstanding requests across the device. Many of those requests landed on the first queue.

Here's why I'd care about that on a SAN. Suppose a device averages 20 requests in flight and each takes an average of 2 milliseconds to complete. At steady state, that's roughly **10,000 IOPS**. At 4 milliseconds, the same 20 requests in flight give you **5,000 IOPS**.

That's just average concurrency divided by average completion time, measured at the same point in the I/O path. You can't plug in the array's 99th-percentile latency and get the same answer.

The [VioStor fix](https://github.com/virtio-win/kvm-guest-drivers-windows/pull/1608) tells StorPort how much work the device can accept and makes better use of the other queues when one fills up. That matters most when the application has enough independent work to keep several queues busy.

Red Hat measured throughput gains of up to about 90% at its highest tested concurrency. Its Windows Server 2025 tests included HammerDB against SQL Server on a 32-vCPU VM and fio on an eight-vCPU VM. For our order desk, I'd start with a smaller question. Can we get back inside the response-time target at 40 users on the storage we already own?

## Start with the disk that holds the data

A VM can boot from one controller and keep its database on another. Here's how I'd check the running virtual machine instance (VMI) for a lab VM named `orders-sql`.

```bash
oc get vmi orders-sql -n orders-lab -o json |
  jq -r '.spec.domain.devices.disks[] |
    [.name, (.disk.bus // .lun.bus // .cdrom.bus // "-"),
     (.serial // "-"), (.cache // "unspecified")] | @tsv'
```

The columns are disk name, bus, serial and cache mode. In Windows, map the data drive to a disk number. This example assumes a basic volume on `D:`.

```powershell
Get-Partition -DriveLetter D | Get-Disk |
    Select-Object Number, FriendlyName, SerialNumber, Size
```

Match the serial if available. Otherwise, use **Device Manager → View → Devices by connection** to trace the disk to its controller. If you have two identical disks, confirm the mapping before testing either one.

The relevant combination is a [disk on the `virtio` bus](https://kubevirt.io/user-guide/storage/disks_and_volumes/) and **`viostor.sys`** in the controller's **Properties → Driver → Driver Details**. Windows can display the name *Red Hat VirtIO SCSI controller* for VioStor. If you find `vioscsi.sys` instead, you're looking at a different driver. I'd leave the bus alone and investigate that path separately.

On the **Driver** tab, record the installed version. Red Hat's article identifies **100.104.104.30300 or later** for this fix. The `virtio-win` package has its own version number. You can check [`release-drivers-versions.txt`](https://docs.redhat.com/en/documentation/red_hat_openshift_virtualization/4.22/administer-virt_updating_virtio_drivers_windows) at the root of the driver CD to see what the media contains.

If the guest already has the fix, skip the driver change. I wouldn't downgrade a working VM to reproduce a benchmark.

## Run the same read test at four depths

Use an isolated clone with a dedicated test volume that matches the data disk’s bus, cache mode and storage class. Check that the test disk uses VioStor too. Coordinate with the storage team if the lab shares an array with production. A read-only test can still saturate a shared path.

Put a fully written, non-sparse test file on that volume, such as a copy of a large, anonymized database backup. Use the same file for both runs. A small file that fits in the array cache can hide the latency you're investigating.

This is a smaller diagnostic test than Red Hat’s fio benchmark. It isolates random reads so we can see what happens as we ask the guest for more I/O.

From a writable directory containing Microsoft's [DiskSpd](https://github.com/microsoft/diskspd), run this in PowerShell. Change the path to your test file. The script runs three passes in about 15 minutes and saves the results in a new folder.

```powershell
$target = 'D:\bench\orders-test.dat'
$phase = 'before'
if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
    throw "Missing test file $target"
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$dir = New-Item -ItemType Directory -Path "$phase-$stamp" -ErrorAction Stop
foreach ($pass in 1..3) {
    foreach ($depth in 1, 4, 16, 32) {
        $out = Join-Path $dir.FullName "pass-$pass-depth-$depth.txt"
        .\diskspd.exe -b8K -r -w0 -Su -L -W15 -d60 -t4 "-o$depth" $target |
            Tee-Object -FilePath $out
        if ($LASTEXITCODE -ne 0) { throw "DiskSpd failed at depth $depth" }
    }
}
```

These are 8 KiB random reads with four threads, a 15-second warm-up and a 60-second measurement. [DiskSpd's `-o` setting](https://github.com/microsoft/diskspd/wiki/Command-line-and-parameters) applies **per thread per target**. With one file, the four runs request up to 4, 16, 64 and 128 outstanding operations. Actual in-flight I/O can be lower. `-Su` bypasses Windows software caching. The storage array can still cache reads.

I picked 16 and 64 because they fall on either side of the roughly 20 requests Red Hat saw. If you only test one synchronous reader, you can miss the problem entirely.

### Update the test guest

For an affected guest, use the supported update procedure for your release, reboot and verify the active driver again. On OpenShift Virtualization 4.22, [Red Hat documents the guest tools installer](https://docs.redhat.com/en/documentation/red_hat_openshift_virtualization/4.22/administer-virt_updating_virtio_drivers_guest_agent_windows). Its defaults also update other drivers and the QEMU guest agent. Record everything that changed before attributing a gain to VioStor alone.

### Compare before and after

Set `$phase` to `'after'` and repeat. Keep the VM on the same worker with the same vCPU count, cache mode, storage and background load. At each depth, compare the median read IOPS and the median of the three p99 read latencies. If the difference is smaller than the variation between runs, repeat the test before drawing a conclusion.

## What I'd do with the results

| What you see | What I'd check next |
| --- | --- |
| IOPS stay about the same at 4 and 16, then rise with the new driver at 64 and 128. | The pattern fits a concurrency limit. Replay the order workload at 40 users and check response time. |
| Both runs flatten at the same depth and array latency climbs. | Match the timestamps to volume throughput limits, competing workloads and storage-path latency. |
| Read IOPS improve, but saving an order still takes too long. | Check SQL Server log flush waits and blocking. This test never wrote a transaction log. |

For the [migration acceptance test](/posts/benchmark-openshift-vms-before-migration/), I'd have the application team replay the same order mix against the same starting data and compare completed orders per minute, error rates and p99 response time.

If the updated guest meets the agreed target at 40 users on the original storage tier, I'd add the verified driver version to the [Windows image standard](/posts/windows-vms-openshift-repeatable-standard/) and leave the SAN purchase out of the migration plan.
