---
title: "Estimating Powershare Backup Hours in Home Assistant"
description: >-
  A method for estimating how long a Cybertruck can back up a house through
  Powershare in Home Assistant: published pack size, a 20% stop floor, and
  three load windows, with the caveats that make the number honest.
date: 2026-11-29 08:04:00 -0600
categories: [Homelab, Automation]
tags: [homelab, home-assistant, tesla, energy, automation]
permalink: /posts/home-assistant-powershare-backup-hours/
social_title: |-
  How many hours
  can the truck run the house?
social_label: Homelab
social_subtitle: Home Assistant · Powershare · Template sensors
---


> Personal site note: views expressed here are my own and do not necessarily
> represent Red Hat or any other organization. Part 4 of my
> [home lab series](/posts/home-lab-overview/). This is a planning estimate, not
> an outage guarantee. There are no live readings from my truck or house in
> this post.
{: .prompt-info }

A truck with a big battery that can back up the house is a great feature until
the power goes out and someone asks, "How long do we have?" The honest answer
is "it depends on the load," but you can do much better than a shrug. This post
is the method I use in Home Assistant to turn that question into a number, with
the assumptions written on the sensor itself.

## What Home Assistant gives you, and what it does not

With the Tesla Fleet integration, Home Assistant sees the energy site and the
vehicle. For this estimate, the useful entities are:

- The vehicle's **battery level** (state of charge, as a percent).
- The site's **house load power** (kW, instantaneous).
- The site's **home usage** energy (kWh, with long-term statistics).
- The site's **battery charged and discharged** energy, which with Powershare
  is the truck feeding the house.

What it does not give you: the pack's kWh capacity, or energy remaining in kWh.
In my setup, the backup reserve setting also had no usable value in Home
Assistant. So two of the inputs have to be assumptions, and the sensor should
say so.

## The method

```text
pack_kWh    = 123          # Tesla's published Cybertruck battery size (assumption)
stop_pct    = 20           # Powershare stops at 20% state of charge (assumption)
usable_kWh  = pack_kWh * max(SoC - stop_pct, 0) / 100
backup_h    = usable_kWh / load_kW
```

Three choices make that formula worth trusting.

### 1. The pack size is a published spec, and it is labeled

Tesla's Cybertruck page lists the battery as 123 kWh, and its Powershare page
lists home backup at up to 11.5 kW continuous. Neither is a live reading from
my truck. Real usable capacity is lower on an aged pack and varies by trim, so
I keep the number in one sensor with a `source` attribute that says exactly
where it came from. If I ever get a better figure, I change it in one place.

### 2. Only count charge above the stop floor

Powershare stops at 20% battery, so the energy below 20% is not available to
the house. The estimate counts only state of charge above 20%. At 20% or below,
usable energy is zero, not negative. This is the single biggest correction. A
naive "123 kWh times SoC" overstates backup by a fifth of the pack.

### 3. Use three load windows, not one

Instantaneous load swings wildly (an oven, an HVAC cycle, or a quiet night), so
one number is misleading. I compute hours against three loads:

| Window | Load source | Good for |
| ------ | ----------- | -------- |
| Now | Instantaneous house load power | "If the power went out right now" |
| 24 hours | Recorder energy change for home usage, divided by elapsed hours | A typical day |
| 7 days | Same, over a week | A conservative planning figure |

The 24 hour and 7 day loads come from **recorder statistics** (the change in the
home usage energy sensor divided by the elapsed hours), not from averaging
instantaneous power samples. Energy over time is a more accurate average than
sampled power.

## The sensors

Below is the pattern as template sensors. Entity ids are placeholders. Map them
to whatever your integration created.

{% raw %}
```yaml
template:
  - sensor:
      - name: EV Backup Pack Energy
        unique_id: ev_backup_pack_energy
        unit_of_measurement: kWh
        state_class: measurement
        state: "{{ 123 }}"
        attributes:
          source: >-
            Tesla published Cybertruck battery size (tesla.com/cybertruck).
            Not a live vehicle reading.

      - name: EV Backup Usable Energy
        unique_id: ev_backup_usable_energy
        unit_of_measurement: kWh
        state_class: measurement
        state: >-
          {% set pack = states('sensor.ev_backup_pack_energy') | float(123) %}
          {% set soc = states('sensor.ev_battery_level') | float(-1) %}
          {% set reserve = 20 %}
          {% if soc >= 0 %}
            {{ (pack * ([soc - reserve, 0] | max) / 100) | round(2) }}
          {% else %}unknown{% endif %}
        availability: "{{ states('sensor.ev_battery_level') | float(-1) >= 0 }}"
        attributes:
          reserve_percent: 20
          reserve_source: >-
            Powershare stops at 20% battery. Labeled constant, not a live
            Home Assistant reading.

      - name: EV Backup Hours Current Load
        unique_id: ev_backup_hours_current_load
        unit_of_measurement: h
        state_class: measurement
        state: >-
          {% set kwh = states('sensor.ev_backup_usable_energy') | float(-1) %}
          {% set load = states('sensor.site_load_power') | float(-1) %}
          {% if kwh >= 0 and load > 0.01 %}{{ (kwh / load) | round(1) }}
          {% else %}unknown{% endif %}
        availability: >-
          {{ states('sensor.ev_backup_usable_energy') | float(-1) >= 0
             and states('sensor.site_load_power') | float(-1) > 0.01 }}
```
{% endraw %}

For the averaged loads, a trigger-based template sensor calls
`recorder.get_statistics` for the home usage energy sensor with `period: hour`
and `types: [change]`, sums the hourly changes, and divides by the elapsed
hours between the first and last rows:

{% raw %}
```yaml
template:
  - trigger:
      - trigger: time_pattern
        minutes: "/5"
      - trigger: homeassistant
        event: start
    action:
      - action: recorder.get_statistics
        data:
          start_time: "{{ (now() - timedelta(hours=24)).isoformat() }}"
          end_time: "{{ now().isoformat() }}"
          statistic_ids:
            - sensor.site_home_usage
          period: hour
          types:
            - change
        response_variable: stats_24h
    sensor:
      - name: Site Load Power 24h Average
        unique_id: site_load_power_24h_average
        unit_of_measurement: kW
        device_class: power
        state_class: measurement
        state: >-
          {% set rows = stats_24h['statistics']['sensor.site_home_usage'] | default([]) %}
          {% set ns = namespace(kwh=0.0) %}
          {% for r in rows %}
            {% if r.get('change') is not none %}
              {% set ns.kwh = ns.kwh + r.change %}
            {% endif %}
          {% endfor %}
          {% if rows | length >= 2 %}
            {% set hours = (as_datetime(rows[-1]['end']) - as_datetime(rows[0]['start'])).total_seconds() / 3600 %}
            {% if hours > 0 %}{{ (ns.kwh / hours) | round(3) }}{% else %}unknown{% endif %}
          {% else %}unknown{% endif %}
```
{% endraw %}

Copy that block for 7 days (`timedelta(days=7)`), then add backup-hour sensors
that divide usable kWh by each average. Refresh every five minutes, on Home
Assistant start, and when usable energy or home usage changes.

## A worked example (illustrative numbers, not mine)

Say the truck is at 60% and the house averages 1.5 kW.

```text
usable_kWh = 123 * (60 - 20) / 100 = 49.2 kWh
backup_h   = 49.2 / 1.5            = 32.8 hours
```

Without the 20% floor you would get 123 x 0.60 / 1.5 = 49.2 hours, which is
50% too optimistic. That is the whole argument for the floor.

## The caveats, written down

The sensor is a planning number. These are the ways it is wrong, and which
direction:

- **Optimistic: it is measured at the house meter.** Inverter and conversion
  losses are not a live figure, so real runtime is somewhat shorter.
- **Pessimistic: the averages include EV charging.** The 24 hour and 7 day loads
  include energy the wall connector used to charge the truck. During a real
  outage the truck is not charging, so typical-day backup hours look a bit worse
  than reality.
- **Ceiling: Powershare has a continuous power limit.** Tesla lists up to 11.5 kW
  continuous. A house load above that is not something the truck can carry,
  whatever the hours say.
- **Assumptions: pack size and stop floor.** Both are labeled constants. If the
  reserve setting ever shows up as a real Home Assistant entity, read it instead
  of hard-coding 20.

## Two Home Assistant lessons from building this

**Point the Energy dashboard's battery percentage at the vehicle.** The site's
own "percentage charged" sensor sat at 0% because there is no dedicated home
battery. Pointing the Energy dashboard's battery state of charge at the vehicle
battery level fixed the display, while kWh in and out stayed on the site's
battery charged and discharged sensors. I changed it with `energy/save_prefs`,
with no restart.

**Do not keep the recorder database on a virtiofs bind mount.** My Home
Assistant runs in a Colima VM. With the config folder bind-mounted from the host,
the recorder's SQLite file was corrupted twice ("database disk image is
malformed"), which broke statistics and made the Energy tab spin forever. I
recovered it with `sqlite3 .recover`, merged the older statistics back, and
moved the recorder database to a Docker volume with `db_url`. Statistics calls
went from failing to returning in milliseconds. This method depends on
statistics, so that fix came first.

**Hide the sensors that are wrong on purpose.** The same missing home battery
left two gateway sensors reporting a bogus 0% battery, which made the
Maintenance view show two low batteries that did not exist. On December 10 I
hid those two entities instead of deleting them, so Maintenance is quiet and
the history is still there if I need it.

## Where the numbers show up in Grafana

The backup-hours panels live on the battery health dashboard in Grafana as well
as on a home and energy dashboard. They had been removed from battery health in an
earlier dashboard cleanup. On December 8 I put all eight back as one
collapsed row: backup kWh, hours left now, hours left on the 24 hour and 7 day
averages, the two load averages, and a chart each for backup hours and house
load. Collapsed rows are not queried until opened, so the duplicate panels cost
nothing while the row is closed. The original panel definitions are saved in a
file that the dashboard generator re-inserts, so regenerating the dashboards does
not lose them.

## Path A vs Path B

**Path A: trust the vehicle app's estimate.** No setup. But it is a black box,
it does not know your house's real load history, and it is not in your
dashboards or automations.

**Path B: compute your own, with the assumptions on the sensor.** A few
template sensors, and every input is visible: published pack size, stop floor,
and which load window you are using.

I run Path B, and the reason is the attributes, not the math. When someone looks
at "backup hours" on a dashboard during a storm, the sensor itself says where
the 123 came from and why it stops at 20%.

## SA takeaway

Every capacity estimate has assumptions. The dangerous ones are the
undocumented ones. Put the source of each constant next to the number, pick the
floor you cannot go below, and show more than one load window. That is how I
want runbooks to read on a cluster too: not "we have N hours of headroom," but
"N hours at last week's load, assuming this spec, stopping at this floor."

Next: [part 5, dashcam archive retention and a quota prune](/posts/dashcam-archive-retention-quota-prune/).

## Further reading

- [Tesla Cybertruck](https://www.tesla.com/cybertruck) (published battery size)
- [Tesla Powershare](https://www.tesla.com/powershare) (continuous power and requirements)
- [Home Assistant template integration](https://www.home-assistant.io/integrations/template/)
- [Home Assistant recorder](https://www.home-assistant.io/integrations/recorder/)

## Related posts

- [Home lab series overview](/posts/home-lab-overview/)
- [Part 3: Immich with GPU ML and a storage watch](/posts/immich-gpu-ml-failover-storage-watch/)
