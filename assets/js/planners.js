'use strict';
(() => {
  const fmt = (value, digits = 2) => value.toLocaleString('en-US', {maximumFractionDigits:digits});
  const minutes = n => fmt(Math.ceil(n * 100) / 100) + ' min';
  const money = n => n > 0 && n < .01 ? '< $0.01' : '$' + n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
  const count = (label,value,min=1) => [label,value,min,1];
  const amount = (label,value,min=0) => [label,value,min,'any'];
  const plans = {
    wave: {
      name:'VMware migration wave',
      hint:'How many VMs can you cut over in a single window?',
      inputs:[count('VMs to move',24),count('Parallel cutovers',4),amount('Final delta per VM (GiB)',30),
        amount('Measured MiB/s per VM',64,.001),amount('Other minutes per batch',22),
        amount('Window (minutes)',120,.01),amount('Reserve (minutes)',10)],
      note:'Each batch runs in parallel at the measured per-VM rate. Batches run sequentially. Include shutdown, conversion, boot and application checks in other minutes. Initial copies must already be complete. Keep dependent VMs together.',
      run(n,parallel,delta,rate,other,window,reserve){
        const copy=delta*1024/rate/60, batch=copy+other, batches=Math.ceil(n/parallel);
        if(!batch) throw Error('Enter a delta or a nonzero batch duration.');
        const fit=Math.max(0,Math.floor((window-reserve)/batch));
        return {'VMs within window':fmt(Math.min(n,fit*parallel))+' of '+fmt(n),'Final copy per batch':minutes(copy),'Time per batch':minutes(batch),'Full wave with reserve':minutes(batches*batch+reserve)};
      }
    },
    sizing: {
      name:'VMware to OpenShift sizing',
      hint:'Estimate the minimum worker count for a VM inventory.',
      inputs:[amount('Total VM vCPUs',640,.01),amount('Total guest RAM (GiB)',2048,.01),
        amount('Planned vCPUs per core',2,.01),amount('Usable cores per worker',56,.01),
        amount('Usable GiB per worker',448,.01),amount('Growth allowance (%)',20),count('Unavailable workers',1,0)],
      note:'Apply growth to demand, divide by usable capacity, round each resource up and add unavailable workers to the larger count. Deduct platform and VM overhead from budgets. Validate CPU contention, largest VM, storage and placement separately.',
      run(cpu,ram,ratio,cores,mem,growth,lost){
        const factor=1+growth/100, c=Math.ceil(cpu*factor/(ratio*cores)), m=Math.ceil(ram*factor/mem);
        return {'Minimum workers':fmt(Math.max(c,m)+lost),'Active for CPU':fmt(c),'Active for RAM':fmt(m),'Limiting resource': c===m?'Both':c>m?'CPU':'RAM'};
      }
    },
    bandwidth: {
      name:'Live migration bandwidth',
      hint:'Size a link for concurrent memory transfers.',
      inputs:[count('Concurrent VMs',3),amount('Memory per VM (GiB)',32,.001),amount('Dirty rate per VM (MiB/s)',40),
        amount('Target duration (minutes)',10,.01),amount('Usable link (%)',80,.01).concat(100),amount('Link speed (Gbps)',10,.001)],
      note:'Memory-only approximation. Required payload equals memory divided by time plus the dirty rate. The link must outpace new writes. Assumes equal VMs and steady rates. Disk traffic, pauses and switchover overhead are excluded.',
      run(n,mem,dirty,time,eff,link){
        const unit=8*1048576/1e9, required=n*(mem*1024/(time*60)+dirty)*unit*100/eff;
        const net=link*eff/100/unit/n-dirty;
        return {'Required link':fmt(Math.ceil(required*100)/100)+' Gbps','At current speed':net>0?minutes(mem*1024/net/60):'Cannot converge','Target':link>=required?'Within budget':'More bandwidth needed'};
      }
    },
    gpu: {
      name:'GPU capacity',
      hint:'Estimate devices and hosts for a fixed serving configuration.',
      inputs:[count('Serving replicas',8),amount('Peak GiB per replica',38,.01),amount('Usable GiB per GPU',80,.01),
        count('GPUs per replica',1),count('Allowed replicas per GPU group',1),count('GPUs per host',8),count('Spare hosts',1,0)],
      note:'Each replica stays within one host. A group is a fixed set of GPUs per replica. Sharing defaults to one replica. Increase only for a tested configuration. Memory must be evenly shardable. Confirm profile compatibility, topology and throughput in a benchmark.',
      run(replicas,peak,usable,width,limit,devices,spares){
        const groups=Math.floor(devices/width), per=Math.min(limit,Math.floor(usable*width/peak));
        if(!groups) throw Error('The GPU group exceeds a single host.');
        if(!per) throw Error('Peak usage exceeds group memory. Revisit sharding or GPU size.');
        const needed=Math.ceil(replicas/per), hosts=Math.ceil(needed/groups);
        return {'Hosts including spares':fmt(hosts+spares),'Active GPUs needed':fmt(needed*width),'Replicas per group':fmt(per),'Total GPUs installed':fmt((hosts+spares)*devices)};
      }
    },
    upgrade: {
      name:'OpenShift upgrade window',
      hint:'Budget a maintenance window using measured rollout times.',
      inputs:[count('Workers in pool',12),count('Workers per batch',2),amount('Minutes per batch',25,.01),
        amount('Control plane and operators (min)',60),amount('Validation (min)',20),amount('Reserve (min)',30),amount('Window (min)',240,.01)],
      note:'One upgrade hop and one worker pool. Round workers divided by batch size up, then add fixed time. Assumes sequential phases. Include drains and reboots in each batch. Check the supported update path, pool health, disruption budgets and available capacity separately.',
      run(n,width,duration,fixed,check,reserve,window){
        if(width>n) throw Error('Batch size exceeds the worker pool.');
        const batches=Math.ceil(n/width),total=fixed+batches*duration+check+reserve;
        return {'Planned duration':minutes(total),'Worker batches':fmt(batches),'Worker rollout':minutes(batches*duration),[total>window?'Window shortfall':'Time remaining']:minutes(Math.abs(window-total))};
      }
    },
    inference: {
      name:'AI inference cost',
      hint:'Project token charges from your own traffic and model prices.',
      inputs:[count('Requests per day',10000,0),amount('Input tokens per request',1500),amount('Output tokens per request',350),
        amount('USD per million input tokens',2),amount('USD per million output tokens',8),count('Days',30)],
      note:'Token counts multiplied by your per-million rates. Prices are illustrative. Use effective rates for cached traffic. Excludes hosting, tools, taxes and other fees.',
      run(n,input,output,ir,or,days){
        const a=n*days*input*ir/1e6,b=n*days*output*or/1e6;
        return {'Period cost':money(a+b),'Daily cost':money((a+b)/days),'Input cost':money(a),'Output cost':money(b)};
      }
    }
  };
  if(typeof module !== 'undefined' && module.exports){module.exports=plans;return;}
  const root=document.getElementById('planning');
  if(!root) return;
  const select=root.querySelector('select'), form=root.querySelector('form'), fields=root.querySelector('fieldset');
  const results=root.querySelector('output'), download=root.querySelector('[data-export]');
  const saved=new Map();
  const element=(tag,text)=>{const el=document.createElement(tag);el.textContent=text;return el;};
  for(const [key,plan] of Object.entries(plans)) select.add(new Option(plan.name,key));
  let inputs,plan,report;
  function calculate(){
    results.replaceChildren();
    saved.set(select.value,inputs.map(i=>i.value));
    download.disabled=true;
    try{
      const bad=inputs.find(i=>!i.validity.valid);
      if(bad) throw Error(bad.parentElement.textContent+' — '+bad.validationMessage);
      const rows=plan.run(...inputs.map(i=>i.valueAsNumber));
      report=[plan.name,'',...inputs.map(i=>i.parentElement.textContent+' = '+i.value),'',
        ...Object.entries(rows).map(([key,value])=>key+' = '+value),'',plan.note].join('\n');
      for(const [key,value] of Object.entries(rows)){
        const row=element('span',key);
        row.append(element('strong',value));
        results.append(row);
      }
      download.disabled=false;
    }catch(error){results.append(element('b',error.message));}
  }
  function render(reset=false){
    plan=plans[select.value];
    root.querySelector('[data-hint]').textContent=plan.hint;
    root.querySelector('[data-note]').textContent=plan.note;
    fields.replaceChildren(element('legend',plan.name));
    inputs=plan.inputs.map(([name,value,min,step,max=1e12],index)=>{
      const label=element('label',name),input=document.createElement('input');
      Object.assign(input,{type:'number',min,max,step,required:true,value:reset?value:(saved.get(select.value)?.[index]??value)});
      label.append(input);fields.append(label);return input;
    });
    calculate();
  }
  select.addEventListener('change',()=>render());
  form.addEventListener('submit',e=>e.preventDefault());
  form.addEventListener('input',calculate);
  root.querySelector('[data-reset]').onclick=()=>render(true);
  download.onclick=()=>{
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([report],{type:'text/plain'}));
    link.download='openshift-'+select.value+'.txt'; link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
  render();root.hidden=false;
})();
