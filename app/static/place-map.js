// Kakao static maps use 500 × 400 logical pixels at double image density.
export function offset(p,c){
  const rad=Math.PI/180, mid=(p.y+c.y)/2*rad, a=6378137, e=.00669438
  const f=1-e*Math.sin(mid)**2
  const east=(p.x-c.x)*rad*a*Math.cos(mid)/Math.sqrt(f)
  const north=(p.y-c.y)*rad*a*(1-e)/f**1.5
  // Local meridian convergence in Kakao's WTM projection.
  const angle=((p.x+c.x)/2-127)*rad*Math.sin(mid)
  return [east*Math.cos(angle)-north*Math.sin(angle),east*Math.sin(angle)+north*Math.cos(angle)]
}
export function overview(points){
  const midpoint=k=>{
    const values=points.map(p=>p[k])
    return (Math.max(...values)+Math.min(...values))/2
  }
  const center={x:midpoint('x'),y:midpoint('y')}
  const span=points.map(p=>{
    const [x,y]=offset(p,center)
    return Math.max(Math.abs(x)/188,Math.abs(y)/132)
  })
  return {center,level:Math.min(13,3+Math.ceil(Math.log2(Math.max(1,...span))))}
}
export function spread(x,y,width,used){
  for(let r=0;r<width;r+=18){
    const count=Math.max(1,Math.ceil(r/6))
    for(let j=0;j<count;j++){
      const a=j*2*Math.PI/count,px=x+r*Math.cos(a),py=y+r*Math.sin(a)
      if(px<17||px>width-17||py<17||py>width*.8-37)continue
      if(used.every(([u,v])=>Math.hypot(px-u,py-v)>=34))return [px,py]
    }
  }
  return [x,y]
}
export function mountMap(root,places,state,select){
  const all=overview([state.origin,...places.map(p=>p.point)])
  const frame=root.querySelector('.map-frame'),img=frame.querySelector('img')
  const pins=frame.querySelector('.pins'),status=root.querySelector('[role=status]')
  const retry=root.querySelector('.retry-map')
  const zoomIn=root.querySelector('.zoom-in'),zoomOut=root.querySelector('.zoom-out')
  const images=state.images??=new Map()
  const imageKey=t=>[t.center.x,t.center.y,t.level].join('/')
  let view,controller,pending,visible
  function controls(){
    zoomIn.disabled=!view||!!pending||view.level<=1
    zoomOut.disabled=!view||!!pending||view.level>=13
    frame.setAttribute('aria-busy',Boolean(pending))
  }
  function draw(){
    if(!view)return
    const w=frame.clientWidth||500,unit=w/500/2**(view.level-3)
    const used=[]
    pins.replaceChildren()
    ;[state.origin,...places.map(p=>p.point)].forEach((p,n)=>{
      if(n&&visible&&!visible.has(n-1))return
      const [dx,dy]=offset(p,view.center)
      const x=w/2+dx*unit,y=w*.4-dy*unit
      if(x<0||x>w||y<0||y>w*.8-24)return
      const [u,v]=n?spread(x,y,w,used):[x,y]
      used.push([u,v])
      if(u!==x||v!==y){
        const line=document.createElement('span')
        line.className='pin-line'
        Object.assign(line.style,{left:x+'px',top:y+'px',width:Math.hypot(v-y,u-x)+'px',transform:'rotate('+Math.atan2(v-y,u-x)+'rad)'})
        pins.append(line)
      }
      const pin=document.createElement(n?'button':'span')
      pin.className=n?'map-pin':'start-dot'
      pin.style.left=u+'px'
      pin.style.top=v+'px'
      if(n){
        pin.type='button'
        pin.textContent=n
        pin.title=n+'번 '+places[n-1].name
        pin.setAttribute('aria-label',pin.title)
        pin.setAttribute('aria-pressed',state.index===n-1)
        pin.onclick=()=>select(n-1)
      }else pin.title='출발지'
      pins.append(pin)
    })
  }
  async function load(target){
    const key=imageKey(target)
    if(pending&&imageKey(pending)===key)return
    controller?.abort()
    const {signal}=controller=new AbortController()
    retry.hidden=true
    pending=target
    controls()
    if(images.has(key)){
      state.image=images.get(key)
      return display(state.image)
    }
    status.textContent='지도를 불러오는 중…'
    try{
      const res=await fetch('/api/places/map',{method:'POST',signal,cache:'no-store',
        headers:{'Content-Type':'application/json','X-Meal-Request':'1'},body:JSON.stringify(target)})
      if(!res.ok)throw Error()
      const blob=await res.blob()
      const src=await new Promise((resolve,reject)=>{
        const reader=new FileReader()
        reader.onload=()=>resolve(reader.result)
        reader.onerror=reject
        reader.readAsDataURL(blob)
      })
      if(signal.aborted)return
      state.image={src,target}
      images.set(key,state.image)
      if(images.size>5){
        const oldest=[...images.keys()].find(k=>k!==imageKey(all))
        images.delete(oldest)
      }
      display(state.image)
    }catch{
      if(signal.aborted)return
      pending=null
      controls()
      status.textContent='지도를 불러오지 못했어요. 목록에서 매장을 확인해 주세요.'
      retry.hidden=false
      retry.onclick=()=>load(target)
    }
  }
  function display({src,target}){
    pending=null
    view=target
    controls()
    img.src=src
    status.textContent=''
    draw()
  }
  const zoom=delta=>load({center:places[state.index].point,level:Math.min(13,Math.max(1,view.level+delta))})
  zoomIn.onclick=()=>zoom(-1)
  zoomOut.onclick=()=>zoom(1)
  root.querySelector('.map-all').onclick=()=>load(all)
  root.querySelector('.map-close').onclick=()=>load({center:places[state.index].point,level:3})
  const observer=typeof ResizeObserver==='function'?new ResizeObserver(draw):null
  observer?.observe(frame)
  if(state.image)display(state.image)
  else load(all)
  return {
    filter(indices){
      visible=indices
      draw()
    },
    highlight(i){
      pins.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',Number(b.textContent)===i+1))
      if(pending&&pending!==all&&pending.center!==places[i].point)return load(all)
      if(!pending&&view&&!pins.querySelector('[aria-pressed=true]'))load(all)
    },
    destroy(){controller?.abort();observer?.disconnect()}
  }
}
