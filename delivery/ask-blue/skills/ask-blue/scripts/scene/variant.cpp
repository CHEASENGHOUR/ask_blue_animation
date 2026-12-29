float phase=0;
extern "C" void shutter(float t){phase=t;}
int mode=0,subject=0;
unsigned char *maskptr;
extern "C" void style(int m,unsigned char* ptr){mode=m;maskptr=ptr;}
// Lantern Shop. Rasterize Blender's posed triangles with a ten-light shop shader.
#include <algorithm>
#include <cmath>
#include <vector>
#include <fstream>
#include <string>
#include <cstdio>
using namespace std;
struct V {
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float b)const{return {x*b,y*b,z*b};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 V unit()const{return *this*(1.f/sqrtf(dot(*this)+1e-16f));}
};
struct M{
 V a;float x;V b;float y;V c;float z;
 V vec(V v)const{return {a.dot(v),b.dot(v),c.dot(v)};}
 V point(V v)const{return vec(v)+V{x,y,z};}
 V norm(V v)const{return vec({v.x/(a.x*a.x+b.x*b.x+c.x*c.x+1.e-16f),v.y/(a.y*a.y+b.y*b.y+c.y*c.y+1.e-16f),v.z/(a.z*a.z+b.z*b.z+c.z*c.z+1.e-16f)}).unit();}
};
struct Vertex{V p,n;float bone,material;};
struct Tri{int a,b,c;};
struct Projected{float x,y,z;V color;};
float clamp1(float a){return max(0.f,min(1.f,a));}
float sq(float a){return a*a;}
float cube(float a){return a*a*a;}
float shine(float a){a=clamp1(a);a*=a;a*=a;a*=a;return a*a;}
V rgb(int n){return {float(n>>16),float(n>>8&255),float(n&255)};}
float smooth(float u){u=clamp1(u);return u*u*(3-2*u);}
float spot(float x,float y,float w){float a=(x*x+y*y)/(w*w); return 1.f/(1+a*a);}
struct Stage{
 int walking=0;
 bool meetingPalms=false;
 vector<unsigned char> surface;
 int headSurface=0,decal=0;
 const float *expression[3]={};
 // Signed-distance facial ink on the actual rasterized head. The fragment
 // has already passed both the sphere silhouette test and the depth test.
 V expressionInk(V base,V p,int actor,float aa){
   auto e=expression[actor];
   const M& h=rig[actor==1?0:37];
   V v=p-V{h.x,h.y,h.z};
   V local=h.a*v.x+h.b*v.y+h.c*v.z;
   if(local.y>-.35f)return base;
   float x=local.x,z=local.z;
   V light=rgb(actor==1?0xffeed8:0xe1fbff),dark=rgb(0x220f21);
   auto paint=[&](float d,V color){
     float coverage=smooth(.5f-d/aa);
     base=base*(1-coverage)+color*coverage;
   };
   // Eyes blend from upright ovals to happy arcs. Gaze is independent of jaw.
   float gaze=x-e[5],side=gaze<0?-1:1;
   float sz=e[side<0?2:3],arc=e[4],tilt=e[10];
   float u=gaze-side*.209f, w=.046f*sz+.044f*arc;
   float a=u/w;
   if(fabsf(a)<1.5f){
     float y=z-e[6]-arc*(.046f-.073f*a*a)-tilt*side*u;
     float r=(.067f*sz)*(1-arc)+.017f*arc;
     r=max(.008f,r);
     float shut=e[14];
     float oval=(sqrtf(a*a+sq(y/r))-1)*min(r,w);
     // Occlude from the top and carry a full-width lid over the iris.
     float lid=(1-1.61f*shut)*r+.012f*shut*a*a;
     float closed=max(fabsf(y-lid)-.013f,w*(fabsf(a)-1.14f));
     float shape=max(oval,y-lid);
     if(shut>.01f)shape=min(shape,closed+.013f*(1-shut));
     if(shut>=.999f)shape=closed;
     paint(shape,light);
   }
   // Round vowels, open grins and closed curved mouths use one continuous contour.
   float halfW=e[7],halfH=e[8],smile=e[9],q=x/halfW;
   if(fabsf(q)<1.3f){
     float y=z-e[12]-smile*q*q;
     float d=(sqrtf(q*q+sq(y/halfH))-1)*halfH;
     float open=smooth((halfH-.014f)*25);
     V inside=dark*open+light*(1-open);
     if(halfH>.038f){
       float tongue=smooth((1-sq(q/.74f)-sq((y/halfH+.78f)/.49f))*10);
       inside=inside*(1-tongue)+rgb(0xf47c7a)*tongue;
       if(e[13]>.01f){
         float teeth=smooth((y/halfH-(1-.57f*e[13]))*22)*e[13];
         inside=inside*(1-teeth)+light*teeth;
       }
     }
     paint(d,inside);
   }
   return base;
 }
 static int feature(int bone){
   if(bone>=74)return 0;
   int n=bone%37;
   return (n==2||n==18||n>=34)?1+bone/37:0;
 }
 vector<Vertex> mesh;vector<Tri> tris;vector<M> poses;
 vector<Projected> pp;int bones,N,W,H,k;
 V eye,front,right,up,bulb[10],warm{255,147,57};
 float lens,level[10],radius[10],drain;bool mirror,wood=false,plaque=false;
 int scene;float turn,slide;V brush,handle;
 V rotateSign(V p){
   float a=3.14159265f*(turn-(turn>.5f)),y=p.y+.54f,z=p.z-1.89f;
   return {p.x,-.54f+y*cosf(a)+z*sinf(a),1.89f+z*cosf(a)-y*sinf(a)};
 }
 unsigned char* image;float* depth;
 Stage(string root){
  ifstream in(root+"/cast.bin",ios::binary);
  int n,m;in.read((char*)&n,4);in.read((char*)&m,4);in.read((char*)&bones,4);in.read((char*)&N,4);
  if(!in||n<1000||n>1000000||m<1000||m>2000000||bones<1||bones>200||(N!=1980))throw runtime_error("cast version");
  mesh.resize(n);tris.resize(m);poses.resize(bones*N);pp.resize(n);
  in.read((char*)mesh.data(),n*sizeof(Vertex));in.read((char*)tris.data(),m*sizeof(Tri));
  ifstream anim(root+"/movement.bin",ios::binary);
  anim.read((char*)poses.data(),poses.size()*sizeof(M));
  if(!in||!anim)throw runtime_error("partial bake");
 }
 Projected project(V p,V color){
  if(spinning)p=coinSpace(p); if(mirror)p.z=-p.z; V ray=p-eye;
  float z=ray.dot(front),q=lens/max(.1f,z);
  return {W*.5f+q*ray.dot(right),H*.5f-q*ray.dot(up),z,color};
 }
 void triangle(Projected a,Projected b,Projected c){
  if(min({a.z,b.z,c.z})<.1f)return;
  int x0=max(0,int(ceilf(min({a.x,b.x,c.x})-.5f))),x1=min(W-1,int(floorf(max({a.x,b.x,c.x})-.5f)));
  int y0=max(0,int(ceilf(min({a.y,b.y,c.y})-.5f))),y1=min(H-1,int(floorf(max({a.y,b.y,c.y})-.5f)));
  if(x0>x1||y0>y1)return;
  float x=b.x-a.x,y=b.y-a.y,u=c.x-a.x,v=c.y-a.y;
  float det=x*v-y*u;
  if(fabsf(det)<1.e-7f)return;
  x/=det;y/=det;u/=det;v/=det;
  a.z=1/a.z;b.z=1/b.z;c.z=1/c.z;
  V ca=a.color*a.z,cb=b.color*b.z-ca,cc=c.color*c.z-ca;
  for(int j=y0;j<=y1;++j){
   float py=j+.5f-a.y;
   for(int i=x0;i<=x1;++i){
    float px=i+.5f-a.x,s=px*v-py*u,t=py*x-px*y;
    if(s<-.00001f||t<-.00001f||s+t>1.00001f)continue;
    float inv=a.z+(b.z-a.z)*s+(c.z-a.z)*t;
    int id=j*W+i;
    // Facial ink only covers visible fragments of its own sphere.
    if(decal){
      if(surface[id]!=decal)continue;
    }else{
      if(inv<=depth[id])continue;
      surface[id]=headSurface;
    }
    if(!decal)depth[id]=inv;if(mode)maskptr[id]=subject;
    V q=(ca+cb*s+cc*t)*(1.f/inv);
    if(mode==2 && q.x<-450.f){
      float l=q.y;
      float facing=-500.f-q.x; bool coral=q.z>1.5f; float glint=q.z-(coral?2.f:0.f); q=coral?rgb(l<.28f?0xa42b4b:l<.79f?0xe84c55:0xff7864):rgb(l<.28f?0x15528a:l<.79f?0x138fc1:0x37c7e0);
      // A thin colored edge inside the ink contour and a small window reflection.
      q=q*(.924f+.092f*l)+(coral?V{56,66,38}:V{45,75,60})*(.7f*smooth((.32f-facing)*6.5f));
      q=q+V{49,52,43}*(.33f*glint+.46f*smooth((glint-.54f)*7));
    }
    if(headSurface && !decal && expression[headSurface]){
      V at=eye+(front+(right*(i+.5f-W*.5f)+up*(H*.5f-j-.5f))*(1/lens))*(1/inv);
      q=expressionInk(q,at,headSurface,1.25f/(inv*lens));
    }
    if(wood){
      V at=eye+(front+(right*(i+.5f-W*.5f)+up*(H*.5f-j-.5f))*(1/lens))*(1/inv);
      float ring=at.z*174+at.y*98+2.6f*sinf(at.x*4+at.z*16)+1.8f*sinf(at.x*9+at.z*19);
      q=q*(1+.073f*sinf(ring)+.04f*sinf(ring*2.13f)+.04f*sinf(ring*.37f));
    }
    unsigned char *p=image+id*3;
    p[0]=clamp(q.z,0.f,255.f);p[1]=clamp(q.y,0.f,255.f);p[2]=clamp(q.x,0.f,255.f);
   }
  }
 }
 V shade(V p,V n,int tag){
  V view=(eye-p).unit();
  float facing=clamp1(n.dot(view)),edge=1.f-facing;
  float x=n.dot(right),y=n.dot(up);
  float sky=clamp1(n.dot({-.45f,-.54f,.71f})),rim=clamp1(n.dot({.46f,.50f,.72f}));
  float shine1=shine(n.dot((view+V{-.48f,-.56f,.67f}).unit()));
  float shine2=shine(n.dot((view+V{.82f,.15f,.55f}).unit()));
  float bounce=0.f,flare=0.f;
  for(int i=0;i<10;i++){
   V delta=bulb[i]-p;
   float d=delta.dot(delta);
   V light=delta.unit();
   bounce+=level[i]*(.07f+.93f*clamp1(n.dot(light)))/(.45f+d);
   flare+=level[i]*shine(n.dot((light+view).unit()))/(.64f+d);
  }
  bool red=tag>10&&tag<20;
  bool grey=tag==33||tag==35; int mat=(tag>=20&&tag<30)||tag>=60?tag:tag%10;
  if(mode && mat==3){
 float l=.47f+.44f*y-.28f*x+.1f*facing;
 if(mode==2)return V{-500.f-facing,l,(red?2.f:0.f)+spot(x+.38f,y-.56f,.14f)};
 return (red?rgb(0xf64c58):rgb(0x119dcc))*(.48f+.58f*l)+V{17,22,39}*(1-l)+V{49,39,29}*(sky*sky*.55f+edge*edge*.5f);
 }
 if(mat==3){
   V base=red?rgb(0x410f29):rgb(0x052339);
   V band=red?rgb(0xff5240):rgb(0x13fffc);
   float desat=red?0.f:(grey?1.f:clamp1(drain));
   if(tag==43){base=rgb(0x281947);band=rgb(0xd08aff);desat=0;}
   if(tag==53){base=rgb(0x173e38);band=rgb(0x8aff9f);desat=0;}
   base=base*(1-desat)+rgb(0x252939)*desat;
   band=band*(1-desat)+rgb(0xa0aaba)*(desat*(grey?.54f:.80f));
   float halo=.84f*cube(edge)+.48f*sq(edge)+.16f*edge;
   float crest=smooth((y-.77f)*4.7f);
   V result=base*(.84f+.30f*sky+.3f*rim)+band*(halo+.06f*sky+.16f*crest);
   result=result+rgb(0xfff5dc)*(.83f*crest*crest+.28f*sq(edge)*edge);
   result=result+rgb(0x79caff)*(.44f*spot(x+.30f,y-.39f,.151f)+.33f*spot(x-.43f,y-.21f,.15f));
   result=result+warm*(.18f*flare+.065f*bounce);
   float side=clamp1(.42f*n.z+.78f*n.y+.25f*n.x);
    if(scene!=2)result=result+warm*((.26f*side+.19f*edge*edge)*(.85f+.35f*n.x)+.15f*spot(x-.6f,y-.44f,.088f));
    return result+band*(.042f*(1-desat));
  }
  if(mat==4)return red?rgb(0xffeed8):rgb(0xe1fbff);
  if(mat==9)return rgb(0x0a0710);
  if(mat>=60){
    float b=level[mat-60];
    V dark=rgb(0x111b32)+rgb(0x6298bf)*(.86f*edge*edge+.75f*shine1+.45f*shine2);
    float wick=1-smooth((fabsf(x)+.28f*fabsf(y)-.19f)*2);
    float window=spot((x+.59f)*2.7f,y-.13f,.22f)+.83f*spot((x-.62f)*3.7f,y-.28f,.28f);
    float glint=.61f*window+.42f*spot(x+.27f,(y-.61f)*3,.25f)+.28f*sq(edge);
    return dark*.72f+rgb(0xd6f5ff)*glint+V{138,56,9}*(b*(.36f+.64f*facing))+V{77,46,4}*(b*wick);
  }
  if(mat==20||mat==6){
    float gl=sq(sin(8*x+3*y+.55f*n.z));
    V alloy=mat==6?rgb(0xd59d46):rgb(0xb66e27);
    return alloy*(.19f+.29f*sky+.65f*gl+.45f*rim)+rgb(0xffedc8)*(.76f*shine1+.85f*shine2+.30f*sq(edge)+.16f*gl*gl*gl)+warm*(.31f*bounce+.62f*flare);
  }
  V base=mat==5?(grey?rgb(0x81899b):red?rgb(0xc3484e):rgb(0x9dc5d7)):mat==8?rgb(0xc5d7e4):mat==7?rgb(0x0b101f):mat==2?rgb(0x315083):mat==22?rgb(0x0d2440):rgb(0x25436a);
  if(mode){
    if(mat==5)base=red?rgb(0xe25253):rgb(0xb3dbf1);
    if(mat==2)base=rgb(0x48689d);
    float d=.49f+.41f*sky+.09f*y-.12f*x;
    float light=d<.44f?.54f:d<.61f?.76f:d<.82f?.96f:1.12f;
    V trim=red?V{53,34,35}:V{27,52,71};
    return base*(light*(.94f+.09f*sky))+V{5,6,14}+trim*(.57f*edge*edge+.35f*rim*rim)+V{16,19,26}*shine1;
  }
 V result=base*(.42f+.71f*sky+.30f*rim)+rgb(0x669ded)*(.15f*edge+.34f*rim*rim+shine1*(mat==7?.65f:.08f));
  float ao=1-.35f*spot(p.z-2.52f,0,.27f)-.26f*spot(p.z-.05f,0,.19f);
  if(mat==1){
    float crease=sinf(p.z*44.f+sin(p.x*12.f)*1.7f+sin(p.y*7.f));
    float fold=.21f*spot(p.z-.78f,0,.17f)+.12f*spot(p.z-1.57f,0,.24f);
    ao*=1+fold*(crease-.35f);
  }
  return result*ao+(scene==2?rgb(0x629ce9):warm)*(.122f*bounce+.14f*flare+.26f*rim*rim*rim);
 }
 void tube(V a,V b,float r,V color){
  V axis=(b-a).unit();
  V side=axis.cross(fabsf(axis.y)>.99f?V{1,0,0}:V{0,1,0}).unit(),out=axis.cross(side);
  Projected prev[2];
  for(int i=0;i<=16;i++){
   float theta=6.2831853f*i/16;
   V norm=side*cosf(theta)+out*sinf(theta);
   V c=color*(.69f+.31f*norm.z)+rgb(0xffefce)*(.3f*shine(norm.dot({0,-.83f,.56f})));
   auto l=project(a+norm*r,c),h=project(b+norm*r,c);
   if(i){triangle(l,prev[0],prev[1]);triangle(l,h,prev[1]);}
   prev[0]=l;prev[1]=h;
  }
 }
 #include "variant.h"
 #include "director.h"
 void fire(int i){
   if(level[i]<=.001f)return;
   V pt=bulb[i];
   pt.z-=.142f*radius[i];
   auto b=project(pt,{});
   if(b.z<=0)return;
   float power=level[i],s=lens/b.z;
   float height=s*(.31f*radius[i])*(.21f+.79f*power)*(1+.061f*sinf(.63f*k));
   float width=s*(.069f*radius[i])*(.37f+.63f*power);
   for(int y=max(0,int(b.y-height*1.1f));y<min(H,int(b.y+.22f*height+1));y++){
     float u=(b.y-y-.5f)/height;
     float r=width*(.12f+.88f*sqrtf(clamp1((u+.06f)*4.6f)))*(1-.95f*clamp1(u));
     float center=b.x+width*u*u*(.55f*sinf(k*.28f)+.28f*sinf(k*.67f));
     for(int x=max(0,int(b.x-width*3));x<min(W,int(b.x+width*3+1));x++){
       int id=y*W+x;
       if(depth[id]*(b.z-(.264f*radius[i]))>1)continue;
       float t=abs(x+.5f-center)/r;
       float alpha=smooth((1.3f-t)*2)*smooth((1-u)*8)*smooth((u+.14f)*9);
       float core=smooth((1.26f-t-u)*1.85f);
       V color=V{255,117+134*core,24+194*core};
       for(int c=0;c<3;c++){
        auto& p=image[3*id+c];
        p=max(float(p),p*(1-alpha)+(&color.x)[2-c]*alpha);
       }
     }
   }
 }
 void frame(int j,int w,int h,const float* q,unsigned char* dst,float* z){
  meetingPalms=false;
  expression[1]=expression[2]=nullptr;
  surface.assign(w*h,0);headSurface=decal=0;
  W=w;H=h;k=j;image=dst;depth=z;
  eye={q[0],q[1],q[2]};front=(V{q[3],q[4],q[5]}-eye).unit();
  right=front.cross({0,0,1}).unit();up=right.cross(front);lens=H*q[6];
  drain=q[7];mirror=q[8]>.5f;
  for(int i=0;i<10;i++){
    auto a=q+9+5*i;
    bulb[i]={a[0],a[1],a[2]-.317f*a[3]};
    radius[i]=a[3];level[i]=a[4];
  }
  if(N==6){scene=k;turn=k==0;slide=(k==1||k==5)?1:0;brush={.135f,-.435f,1.98f};handle={.36f,0,.933f};}
  else{scene=int(q[59]);turn=q[60];slide=q[61];brush={q[62],q[63],q[64]};handle={sinf(q[65]),0,cosf(q[65])};}
  extra=q+59;scene=int(extra[12]);subject=0;if(rig)direct();else set();subject=1;
  M sample[201];
  for(int j=0;j<bones;j++){
    if(rig){sample[j]=rig[j];continue;}
    M a=poses[k*bones+j], b=poses[clamp(k+(phase<0?-1:1),0,N-1)*bones+j];
    float f=fabsf(phase);
    sample[j]={a.a+(b.a-a.a)*f,a.x+(b.x-a.x)*f,a.b+(b.b-a.b)*f,a.y+(b.y-a.y)*f,a.c+(b.c-a.c)*f,a.z+(b.z-a.z)*f};
  }
  for(size_t i=0;i<mesh.size();i++){
   auto &v=mesh[i];auto &m=sample[int(v.bone)];
   V local=v.p;
   // Fit the jacket under its floating trim in profile. Leave the lapel,
   // shirt and tie layers intact and adjust only the front of the fabric.
   int bone=int(v.bone),tag=int(v.material)%10;
   if(((bone==1 && (walking&1))||(bone==38 && (walking&2))) && tag==1 && local.y<0){
     float z=local.z;
     float radius=z<.41f?.265f-.05f*(z+.01f):z<1.f?.244f+.106f*(z-.41f):.307f-.56f*(z-1.f);
     if(z<1.11f) local.y*=1.f+(.299f/radius-1.f)*smooth(-local.y/.2f);
   }
   if((walking&4) && bone==1){
     // Tailoring follows the reclining jacket. Keep the rear support plane flat.
     float flat=smooth(-sample[1].a.z)*smooth(-sample[1].c.y);
     if(local.y>0)local.y+=flat*(min(.265f,local.y*1.12f)-local.y);
     if(tag!=1 && local.y<0){
       float y=-.299f*(1.f-.53f*sq(local.x/.48f));
       local.y+=flat*(y-(tag==7?.019f:tag==6?.014f:.008f)-local.y);
     }
   }
   V pos=m.point(local);
   if(meetingPalms){
     // Compress the soft pads against their shared tangent plane.
     if(bone>=135 && bone<152)pos.x=min(pos.x,0.f);
     if(bone>=84 && bone<101)pos.x=max(pos.x,0.f);
   }
   if(abs(pos.x)>14||pos.z<-10|| (scene==6 && (v.material>=60||v.material==20|| (v.material>=10&&v.material<20)||v.material==26))){pp[i].z=-1;continue;} if(v.material>=25&&v.material<30){
    // Curvature changes sign through neutral without collapsing the bevel.
    float arc=.045f*sq(v.p.x/.15f);
    V axis={m.a.z,m.b.z,m.c.z};
    auto &h=sample[bone>=37?37:0];
    float sign=axis.dot({h.a.z,h.b.z,h.c.z})<0?-1.f:1.f;
    pos=pos+axis.unit()*(v.p.z-arc)*(sign*1.18f-sqrtf(axis.dot(axis)));
    pp[i]=project(pos,rgb(v.material!=26?0xe1fbff:0xffeed8));
   }else pp[i]=project(pos,shade(pos,m.norm(v.n),int(v.material)));
   if(int face=feature(bone)){
     auto &h=sample[face==2?37:0];
     V center{h.x,h.y,h.z},normal=(pos-center).unit();
     if((pos-center).dot(pos-center)<sq(.684f)){pp[i].z=-1;continue;}
     pos=center+normal*.707f;
     if(normal.dot((eye-pos).unit())<=.03f)pp[i].z=-1;
     else pp[i]=project(pos,pp[i].color);
   }
  }
  for(auto t:tris){
    int b=int(mesh[t.a].bone);
    if(feature(b))continue;
    headSurface=b==0?1:b==37?2:0;
    triangle(pp[t.a],pp[t.b],pp[t.c]);
  }
  for(auto t:tris){
    decal=feature(int(mesh[t.a].bone));
    if(decal&&!expression[decal])triangle(pp[t.a],pp[t.b],pp[t.c]);
  }
  headSurface=decal=0;

 }
};
extern "C" void walking_cast(Stage* s,int mask){s->walking=mask;}
extern "C" void direct_frame(Stage* s,const M* rig,const float* cue){s->rig=rig;s->cue=cue;}
extern "C" Stage* open_stage(const char* path){try{return new Stage(path);}catch(...){return nullptr;}}
extern "C" void render(Stage* s,int frame,int w,int h,const float* q,unsigned char* dst,float* z){s->frame(frame,w,h,q,dst,z);}
// Soft ambient occlusion from nearby surfaces. Ignore depth jumps at silhouettes.
extern "C" void occlude(unsigned char* dst,int w,int h,const float* z){
 int r=max(2,h/157);
 for(int j=r;j<h-r;j++)for(int i=r;i<w-r;i++){
   int k=j*w+i;
   if(z[k]<.002f)continue;
   float m=z[k],occ=0;
   for(int off:{-r,r,-w*r,w*r,-(r/2)*w,-r/2,r/2,(r/2)*w}){
    float d=(z[k+off]-m)/(m*m);
    if(d>.009f && d<.28f)occ+=min((d-.009f)*29,1.f)*min(1.f,(.28f-d)*6);
   }
   for(int c=0;c<3;c++)dst[k*3+c]*=1-.045f*occ;
 }
}
extern "C" void grade(unsigned char* dst,int w,int h,const V* glow,const float* mask){
 for(int j=0;j<h;j++){
  float y=max(0.f,(j+.5f)*192/h-.5f);int v=min(int(y),190);y-=v;
  for(int i=0;i<w;i++){
   float x=max(0.f,(i+.5f)*108/w-.5f);int u=min(int(x),106);x-=u;
   int k=v*108+u;
   V a=(glow[k]*(1-x)+glow[k+1]*x)*(1-y)+(glow[k+108]*(1-x)+glow[k+109]*x)*y;
   float shade=(mask[k]*(1-x)+mask[k+1]*x)*(1-y)+(mask[k+108]*(1-x)+mask[k+109]*x)*y;
   for(int c=0;c<3;c++){
    float g=(&a.x)[c],s=dst[c]*shade;
    dst[c]=clamp(s+(255-s)*g/(1+g),0.f,255.f);
   }
   dst+=3;
  }
 }
}
