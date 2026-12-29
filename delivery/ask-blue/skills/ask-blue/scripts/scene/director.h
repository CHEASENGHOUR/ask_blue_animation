// Optional authored frame. The Python caller owns the buffers through render().
const M *rig=nullptr;
const float *cue=nullptr;
void orb(V center,V r,V tint){
 Projected prev[33]{};
 for(int i=0;i<=20;i++){
  float a=(i-10)*.157079633f;
  Projected last{},old{};
  for(int j=0;j<=32;j++){
   float b=j*.196349541f;
   V n={cosf(a)*cosf(b),cosf(a)*sinf(b),sinf(a)};
   V p=center+V{n.x*r.x,n.y*r.y,n.z*r.z};
   V view=(eye-p).unit(), key={-.42f,-.57f,.70f};
   float d=n.dot(key),edge=1-clamp1(n.dot(view));
   V c=tint*(d>.42f?1.14f:d>-.18f?.93f:.65f)+rgb(0x9feaff)*(.58f*sq(edge))+rgb(0xfff5de)*shine(n.dot((view+key).unit()));
   auto v=project(p,c);
   if(i&&j){triangle(old,last,v);triangle(old,prev[j],v);}
   old=prev[j];prev[j]=last=v;
  }
 }
}
void direct(){
 if(scene)city();
 if(scene==2)lift();
 if(scene==3)theatre(2.24,0);
 if(scene==1)fair();
 const float* q=cue;
 if(q[0]){
  Avian b{};
  b.origin={q[1],q[2],q[3]};
  b.yaw=q[4];b.pitch=q[5];b.roll=q[6];b.spread=q[7];b.phase=q[8];b.power=q[9];
  b.tuck=q[10];b.head=q[11];b.blink=q[12];b.look=q[13];b.tail=q[14];b.bob=q[15];
  b.time=q[16];b.beak=q[17];b.gap=q[18];b.signal=q[19];
  for(int j=0;j<2;j++)b.feet[j]={.006f-.16f*b.tuck,j?.065f:-.065f,.225f*b.tuck};
  subject=2;kingfisher(b);
 }
 int count=int(q[20]);q+=21;
 for(int i=0;i<count;i++,q+=15){
  subject=q[11]?3:0;
  V a={q[1],q[2],q[3]},d={q[4],q[5],q[6]},c={q[7],q[8],q[9]};
  switch(int(q[0])){
   case 7:meetingPalms=true;break;
   case 6:expression[q[1]>0?2:1]=q;break;
   case 0:orb(a,d,c);break;
   case 1:block(a,d,c);break;
   case 2:tube(a,d,q[10],c);break;
   case 3:rim(a,d.x,d.y,d.z,c);break;
   case 5:{
     V e={q[12],q[13],q[14]};
     V n=(d-a).cross(e-a).unit();
     auto color=c*(.68f+.42f*abs(n.dot({-.42f,-.57f,.70f})));
     triangle(project(a,color),project(d,color),project(e,color));
     break;
   }
   case 4:shell(a,d,q[10],q[10],c);break;
  }
 }
}
