// MOGALKA Kit / analytics 1.0.0. One consented, bounded and quiet sender for the
// launcher of all games. Node or the Electron main process, no dependencies.
// Speaks PostHog Capture v1: https://posthog.com/docs/api/capture-v1
// Nothing here may ever delay or break the caller: every failure ends in this file.
import {createHash,randomBytes,randomUUID} from 'node:crypto'
import {mkdirSync,readFileSync,renameSync,writeFileSync} from 'node:fs'
import path from 'node:path'

const LIBRARY='mogalka-analytics/1.0.0'
export const EU='https://eu.i.posthog.com'
export const LIMITS={queue:500,batch:50,daily:600,age:3*86400000,every:30000,timeout:8000,retry:[60000,30*60000]}

const word=/^[A-Za-z][A-Za-z0-9_-]{0,39}$/
const key=/^[a-z][a-z0-9_]{0,31}$/
// Names that would carry a person, a secret or a way into a private room.
const personal=/(^|_)(name|nick|nickname|email|mail|phone|ip|address|token|ticket|key|secret|password|code|room|identity|user|player_id|friend|peer|message|text|chat|path|url|x|y|z|pos|position)$/
const opaque=/[0-9a-f]{12,}|\d{5,}/i
// Two or three parts. Four would be an address on the network.
const version=/^\d{1,4}\.\d{1,4}(\.\d{1,4})?$/
/** Only flags, finite numbers, versions and short Latin words survive. Everything else is dropped. */
export function clean(props,most=16){
  const out={}
  if(!props||typeof props!=='object'||Array.isArray(props))return out
  for(const [k,v] of Object.entries(props)){
    if(Object.keys(out).length>=most)break
    if(!key.test(k)||personal.test(k))continue
    if(typeof v==='boolean')out[k]=v
    else if(typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=5e9)out[k]=Math.round(v*100)/100
    else if(typeof v==='string'&&(version.test(v)||word.test(v)&&!opaque.test(v.replaceAll('-',''))))out[k]=v
  }
  return out
}
export const slug=(value,fallback='failed')=>typeof value==='string'&&word.test(value)&&!opaque.test(value)?value.toLowerCase():fallback

/** Time-ordered UUID. The same one goes with every retry, so a repeat is not counted twice. */
export function uuid7(now=Date.now()){
  const b=randomBytes(16)
  b.writeUIntBE(now,0,6)
  b[6]=b[6]&15|112
  b[8]=b[8]&63|128
  const h=b.toString('hex')
  return [h.slice(0,8),h.slice(8,12),h.slice(12,16),h.slice(16,20),h.slice(20)].join('-')
}
/** One pseudonym per account, equal in all games and on all computers. The account id never leaves. */
export const pseudonym=(space,account)=>{
  const h=createHash('sha256').update(space+'/analytics/1/'+account).digest('hex')
  return [h.slice(0,8),h.slice(8,12),'8'+h.slice(13,16),'8'+h.slice(17,20),h.slice(20,32)].join('-')
}

export class Analytics{
  /**
   * file: where consent and unsent events are kept. space: a constant of the product.
   * token: the public project token (phc_…). Without a valid one everything stays off.
   * local: allow a loopback server and no other, for tests and development.
   */
  constructor({file,token,space,host=EU,base={},testers=[],local=false,request=fetch,limits={},now=Date.now}){
    Object.assign(this,{file,token,space,host,base,testers,request,now})
    this.limits={...LIMITS,...limits}
    let place
    try{place=new URL(host)}catch{/* unavailable */}
    this.available=/^phc_[A-Za-z0-9_-]{8,120}$/.test(token??'')&&!!place&&
      (local?place.protocol==='http:'&&place.hostname==='127.0.0.1':host===EU)
    this.id=null
    this.queue=[]
    this.consents={}
    this.spent={day:0,count:0}
    this.failures=0
    this.pauseUntil=0
    if(!this.available)return
    try{
      const saved=JSON.parse(readFileSync(file,'utf8'))
      if(saved.consents&&typeof saved.consents==='object')
        for(const [id,v] of Object.entries(saved.consents))if(typeof v?.allowed==='boolean')this.consents[id]=v
      if(Array.isArray(saved.queue))this.queue=saved.queue.filter(e=>this.fits(e)).slice(-this.limits.queue)
      if(Number.isInteger(saved.spent?.day)&&Number.isInteger(saved.spent?.count))this.spent=saved.spent
      this.seen=saved.seen
    }catch{/* First start or a damaged file: no consent, no events. */}
  }
  fits(e){
    return !!e&&typeof e.event==='string'&&typeof e.uuid==='string'&&this.consents[e.distinct_id]?.allowed===true&&
      this.now()-Date.parse(e.timestamp)<this.limits.age
  }
  /** The signed-in account or null. Events already waiting keep the pseudonym they were made with. */
  bind(account){this.id=this.available&&account?pseudonym(this.space,account):null}
  /** null: not asked yet. */
  get choice(){return this.id?this.consents[this.id]?.allowed??null:null}
  get on(){return this.choice===true}
  choose(allowed){
    if(!this.id||typeof allowed!=='boolean')return
    this.consents[this.id]={allowed,at:new Date(this.now()).toISOString(),version:1}
    if(!allowed){
      this.queue=this.queue.filter(e=>e.distinct_id!==this.id)
      if(this.sending?.ids.has(this.id))this.sending.stop.abort()
    }
    this.save()
  }
  /**
   * who: the pseudonym at the start of something long, such as a game session.
   * session: a uuid7 of that session. match: a short hash, equal for everybody in one match.
   */
  track(event,props={},{who=this.id,session,match}={}){
    if(!this.available||!who||this.consents[who]?.allowed!==true||!/^[a-z][a-z0-9_]{2,49}$/.test(event))return false
    const now=this.now(),day=Math.floor(now/86400000)
    if(this.spent.day!==day)this.spent={day,count:0}
    if(this.spent.count>=this.limits.daily)return false
    this.spent.count++
    this.queue.push({event,uuid:uuid7(now),distinct_id:who,timestamp:new Date(now).toISOString(),
      ...session&&{session_id:session},options:{process_person_profile:true},
      properties:{...clean(props,24),.../^[0-9a-f]{16}$/.test(match)&&{match_key:match},...this.base,...this.testers.includes(who)&&{is_test:true},$geoip_disable:true}})
    if(this.queue.length>this.limits.queue)this.queue.splice(0,this.queue.length-this.limits.queue)
    if(this.queue.length>=this.limits.batch)void this.flush()
    else this.schedule(this.limits.every)
    return true
  }
  schedule(delay){
    if(this.timer||this.closed)return
    this.timer=setTimeout(()=>{this.timer=null;void this.flush()},delay)
    this.timer.unref?.()
  }
  async flush(){
    if(!this.available||this.closed||this.sending)return
    this.queue=this.queue.filter(e=>this.fits(e))
    if(!this.queue.length)return
    const early=this.pauseUntil-this.now()
    if(early>0){this.schedule(early);return}
    const events=this.queue.slice(0,this.limits.batch),stop=new AbortController()
    // The same request id for the same events, as the protocol asks for a retry.
    const first=events[0].uuid+events.length
    if(this.attempt?.first!==first)this.attempt={first,id:randomUUID(),count:0}
    this.sending={stop,ids:new Set(events.map(e=>e.distinct_id))}
    clearTimeout(this.timer);this.timer=null
    let done,wait=0
    try{
      const at=new Date(this.now()).toISOString()
      const res=await this.request(this.host+'/i/v1/analytics/events',{method:'POST',redirect:'error',
        signal:AbortSignal.any([stop.signal,AbortSignal.timeout(this.limits.timeout)]),
        headers:{Authorization:'Bearer '+this.token,'Content-Type':'application/json','User-Agent':LIBRARY,
          'PostHog-Sdk-Info':LIBRARY,'PostHog-Request-Id':this.attempt.id,
          'PostHog-Attempt':String(++this.attempt.count),'PostHog-Request-Timestamp':at},
        body:JSON.stringify({created_at:at,batch:events})})
      if([404,408,429,500,502,503,504].includes(res.status)){
        wait=Math.min(86400000,1000*(Number(res.headers.get('retry-after'))||0))
        await res.body?.cancel()
      }else if(res.ok){
        const {results={}}=await res.json().catch(()=>({}))
        done=events.filter(e=>results[e.uuid]?.result!=='retry')
      }else{
        // A refused request will not get better: a wrong token, a spent quota, a bad batch.
        done=events
        if([401,402].includes(res.status))this.pauseUntil=this.now()+86400000
        await res.body?.cancel()
      }
    }catch{/* Offline, a timeout or a withdrawn consent. */}
    this.sending=null
    if(this.closed)return
    const gone=new Set(done?.map(e=>e.uuid))
    this.queue=this.queue.filter(e=>!gone.has(e.uuid)&&this.fits(e))
    if(gone.size===events.length)this.failures=0
    else if(!stop.signal.aborted){
      const [low,high]=this.limits.retry
      const delay=Math.max(wait,Math.min(high,low*2**this.failures)*(.75+Math.random()/2))
      this.failures=Math.min(this.failures+1,10)
      this.pauseUntil=this.now()+delay
    }
    this.save()
    if(this.queue.length)this.schedule(Math.max(this.pauseUntil-this.now(),1000))
  }
  save(){
    if(!this.available)return
    try{
      mkdirSync(path.dirname(this.file),{recursive:true})
      writeFileSync(this.file+'.new',JSON.stringify({consents:this.consents,queue:this.queue,spent:this.spent,seen:this.seen}),{mode:0o600})
      renameSync(this.file+'.new',this.file)
    }catch{/* No disk space, no analytics. */}
  }
  /** Never waits for the network. Whatever is left goes out at the next start. */
  close(){
    if(this.closed)return
    this.closed=true
    clearTimeout(this.timer)
    this.sending?.stop.abort()
    this.save()
  }
}
