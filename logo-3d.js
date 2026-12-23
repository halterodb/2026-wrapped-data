// Turns the homepage logo into a solid that rotates. The PNG stays in place until the first frame is ready.
const TURN=12000 // ms per turn
const STILL=-.5 // angle shown when the visitor asks for less motion
const GRID=512

const VERTEX=`#version 300 es
in vec2 p;out vec2 uv;
void main(){uv=vec2(p.x+1.,1.-p.y)*.5;gl_Position=vec4(p,0,1);}`

// The logo is its outline extruded with rounded edges, drawn by marching along each pixel's ray.
const FRAGMENT=`#version 300 es
precision highp float;precision highp sampler2D;
in vec2 uv;out vec4 color;
uniform sampler2D art,field;uniform float angle,pixel;
const vec2 C=vec2(.5,.5335);const float H=.065,R=.012,D=2.6;
float flatDistance(vec2 q){return texture(field,q+C).r;}
float solid(vec3 q){
 vec2 w=vec2(flatDistance(q.xy),abs(q.z)-H)+R;
 return min(max(w.x,w.y),0.)+length(max(w,0.))-R;
}
void main(){
 float c=cos(angle),s=sin(angle);
 mat3 turn=mat3(c,0,s,0,1,0,-s,0,c);
 vec3 from=turn*vec3(0,0,D),ray=turn*normalize(vec3(uv-C,H-D));
 vec3 size=vec3(.402,.248,H+.004),a=(-size-from)/ray,b=(size-from)/ray,lo=min(a,b),hi=max(a,b);
 float t=max(lo.x,max(lo.y,lo.z)),end=min(hi.x,min(hi.y,hi.z)),nearest=1.,best=t;
 color=vec4(0);
 if(t>end)return;
 for(int i=0;i<72&&t<end;i++){
  float d=solid(from+ray*t);
  if(d<nearest){nearest=d;best=t;}
  if(d<.0004)break;
  t+=max(d*.9,.0006);
 }
 float cover=1.-smoothstep(.0004,.0004+pixel,nearest);
 if(cover<=0.)return;
 vec3 q=from+ray*best;vec2 e=vec2(.0022,0);
 vec3 n=normalize(vec3(solid(q+e.xyy)-solid(q-e.xyy),solid(q+e.yxy)-solid(q-e.yxy),solid(q+e.yyx)-solid(q-e.yyx))+1e-6);
 vec2 out2=vec2(flatDistance(q.xy+e.xy)-flatDistance(q.xy-e.xy),flatDistance(q.xy+e.yx)-flatDistance(q.xy-e.yx));
 out2/=max(length(out2),1e-5);
 // Side walls take the fill just inside the black line, so they never disappear against the dark page.
 float wall=smoothstep(.45,.8,1.-abs(n.z)),inset=mix(.004,.019,wall);
 vec3 base=texture(art,q.xy-out2*max(flatDistance(q.xy)+inset,0.)+C).rgb;
 vec3 v=vec3(c*n.x-s*n.z,n.y,s*n.x+c*n.z);
 vec3 light=normalize(vec3(-.45,-.6,.8));
 float shade=.6+.35*max(dot(v,light),0.)+.3*max(dot(v,vec3(.7,-.3,.65)),0.)+.1*max(v.z,0.);
 float shine=pow(max(dot(v,normalize(light+vec3(0,0,1))),0.),40.)*.22;
 color=vec4(min(base*min(shade,1.)+shine*(1.-wall*.5),1.),1.)*cover;
}`

// Signed distance to the logo's outline, in image widths (exact Euclidean transform, one axis at a time).
function distanceField(alpha){
 const n=GRID,far=1e9
 const pass=(values,offset,step)=>{
  const f=new Float64Array(n),v=new Int32Array(n),z=new Float64Array(n+1)
  for(let i=0;i<n;i++)f[i]=values[offset+i*step]
  let k=0
  z[0]=-far;z[1]=far
  for(let q=1;q<n;q++){
   let s
   do{const r=v[k];s=(f[q]+q*q-f[r]-r*r)/(2*(q-r))}while(s<=z[k]&&--k>-1)
   v[++k]=q;z[k]=s;z[k+1]=far
  }
  k=0
  for(let q=0;q<n;q++){
   while(z[k+1]<q)k++
   values[offset+q*step]=(q-v[k])**2+f[v[k]]
  }
 }
 const transform=inside=>{
  const d=new Float64Array(n*n)
  for(let i=0;i<d.length;i++)d[i]=(alpha[i]>127)===inside?0:1e6
  for(let x=0;x<n;x++)pass(d,x,n)
  for(let y=0;y<n;y++)pass(d,y*n,1)
  return d
 }
 const outside=transform(true),within=transform(false)
 const field=new Float32Array(n*n),smooth=new Float32Array(n*n)
 for(let i=0;i<field.length;i++)field[i]=(Math.sqrt(outside[i])-Math.sqrt(within[i]))/n
 // A light blur removes the pixel steps that would show in the shading.
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){
  let sum=0
  for(let j=-1;j<2;j++)for(let i=-1;i<2;i++)
   sum+=field[Math.min(n-1,Math.max(0,y+j))*n+Math.min(n-1,Math.max(0,x+i))]*(2-Math.abs(i))*(2-Math.abs(j))
  smooth[y*n+x]=sum/16
 }
 return smooth
}

async function start(){
 const image=document.querySelector('.logo img')
 await image.decode()
 const canvas=document.createElement('canvas')
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:false,powerPreference:'low-power'})
 if(!gl)return
 const program=gl.createProgram()
 for(const [type,source] of [[gl.VERTEX_SHADER,VERTEX],[gl.FRAGMENT_SHADER,FRAGMENT]]){
  const shader=gl.createShader(type)
  gl.shaderSource(shader,source)
  gl.compileShader(shader)
  gl.attachShader(program,shader)
 }
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))return
 gl.useProgram(program)
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW)
 const corner=gl.getAttribLocation(program,'p')
 gl.enableVertexAttribArray(corner)
 gl.vertexAttribPointer(corner,2,gl.FLOAT,false,0,0)

 const sketch=document.createElement('canvas')
 sketch.width=sketch.height=GRID
 const pen=sketch.getContext('2d',{willReadFrequently:true})
 pen.drawImage(image,0,0,GRID,GRID)
 const alpha=pen.getImageData(0,0,GRID,GRID).data.filter((_,i)=>i%4===3)
 const texture=(unit,name,filter)=>{
  gl.activeTexture(gl.TEXTURE0+unit)
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture())
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,filter)
  gl.uniform1i(gl.getUniformLocation(program,name),unit)
 }
 texture(0,'art',gl.LINEAR_MIPMAP_LINEAR)
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image)
 gl.generateMipmap(gl.TEXTURE_2D)
 texture(1,'field',gl.LINEAR)
 gl.texImage2D(gl.TEXTURE_2D,0,gl.R16F,GRID,GRID,0,gl.RED,gl.FLOAT,distanceField(alpha))

 const angleAt=gl.getUniformLocation(program,'angle'),pixelAt=gl.getUniformLocation(program,'pixel')
 const calm=matchMedia('(prefers-reduced-motion: reduce)')
 let angle=0,speed=0,last=0,frame=0,visible=true
 const draw=()=>{
  const side=Math.round(Math.min(image.clientWidth*Math.min(devicePixelRatio,2),480))
  if(canvas.width!==side)canvas.width=canvas.height=side
  gl.viewport(0,0,side,side)
  gl.uniform1f(angleAt,calm.matches?STILL:angle)
  gl.uniform1f(pixelAt,1.2/side)
  gl.drawArrays(gl.TRIANGLES,0,3)
 }
 const tick=now=>{
  const step=Math.min(now-last,50)
  last=now
  speed=Math.min(1,speed+step/900) // starts from the flat logo's pose and eases in
  angle=(angle+step*speed*2*Math.PI/TURN)%(2*Math.PI)
  draw()
  frame=requestAnimationFrame(tick)
 }
 const update=()=>{
  cancelAnimationFrame(frame)
  if(gl.isContextLost())return
  if(visible&&!document.hidden&&!calm.matches){
   last=performance.now()
   frame=requestAnimationFrame(tick)
  }else draw()
 }
 canvas.addEventListener('webglcontextlost',()=>{
  cancelAnimationFrame(frame)
  canvas.remove()
  image.style.visibility=''
 })
 draw()
 image.after(canvas)
 image.style.visibility='hidden'
 new IntersectionObserver(entries=>{visible=entries.at(-1).isIntersecting;update()}).observe(canvas)
 document.addEventListener('visibilitychange',update)
 calm.addEventListener('change',update)
 addEventListener('resize',update)
 update()
}

const begin=()=>start().catch(()=>{}) // the PNG is still there if anything fails
if('requestIdleCallback' in window)requestIdleCallback(begin,{timeout:1500})
else setTimeout(begin,200)
