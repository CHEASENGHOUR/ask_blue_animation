 // Oak sales counter, front door and shop fittings. Positions in rig space.
 void block(V a,V d,V color,bool grain=false){
    wood=grain;
    V dx={d.x*.5f,0,0},dy={0,d.y*.5f,0},dz={0,0,d.z*.5f};
    auto plane=[&](V p,V u,V v,float f){
      auto corner=[&](V pos){
         float warmth=0;
         for(int i=0;i<10;i++){V b=bulb[i]-pos;warmth+=level[i]/(1+b.dot(b)*3);}
         return project(pos,color*(f*(.67f+.28f*(1-drain)))+warm*(warmth*.15f));
      };
      auto bl=corner(p-u-v),tl=corner(p-u+v),br=corner(p+u-v),tr=corner(p+u+v);
      triangle(bl,tl,tr);triangle(bl,br,tr);
    };
    plane(a-dy,dx,dz,1);plane(a+dz,dx,dy,1.44f);plane(a-dz,dx,dy,.47f);
    plane(a-dx,dy,dz,.75f);plane(a+dx,dy,dz,.67f);
    wood=false;
 }
 // Inlaid clockwork in the shop rig's right-handed coordinates. The face points toward -Y.
 static constexpr float pi=3.14159265f,tau=2*pi;
 V brass=rgb(0xe69942),pale=rgb(0xffda83),ink=rgb(0x0a1527),bronze=rgb(0xa05a22),oak=rgb(0x77391f),enamel=rgb(0x142539),ebony=rgb(0x291622);
 V axisY={0,1,0};
 V polar(float a){return {sinf(a),0,cosf(a)};}
 V gleam(V p,V col,float ang,float l){
    float band=sin(3.4f*ang+.64f*p.x+.24f*p.z);
    float f=.65f+.18f*sinf(1.53f*p.x+p.z*1.7f)+.13f*cosf(ang*3+.6f)+.10f*band;
    float gl=shine(cosf(ang*3.5f+p.x*.62f+.36f))+.53f*shine(sinf(p.z*1.72f+p.x*.95f));
    return col*(f*l)+rgb(0xffefdd)*(gl*.26f*l*l);
 }
 void quad(V a,V b,V c,V d,V ca,V cb){
    auto aa=project(a,ca),bb=project(b,cb),cc=project(c,cb),dd=project(d,ca);
    triangle(aa,bb,cc);triangle(aa,cc,dd);
 }
 void rim(V o,float r,float width,float deep,V tint,float mult=1,int n=144){
    float inner=max(0.f,r-width),edge=min(width*.24f,.018f);
    for(int j=0;j<n;j++){
        float a=tau*j/n,b=tau*(j+1)/n;
        V x=polar(a),y=polar(b),z=axisY;
        V ca=gleam(o+x*r,tint,a,mult),cb=gleam(o+y*r,tint,b,mult);
        auto strip=[&](float r1,float y1,float r2,float y2,float f){
          quad(o+x*r1+z*y1,o+y*r1+z*y1,o+y*r2+z*y2,o+x*r2+z*y2,ca*f,cb*f);
        };
        strip(r,deep,r,edge,.37f);
        strip(r,edge,r-edge,0,1.52f);
        strip(r-edge,0,inner+edge,0,.97f);
        strip(inner+edge,0,inner,edge,.63f);
        strip(inner,edge,inner,deep,.29f);
        if(!inner)strip(edge*1.1f,0,0,0,1.f);
    }
 }
 void rod(V o,float a,float len,float w,float thick,V color){
    V v=polar(a)*(len*.5f),u=polar(a+pi/2)*(w*.5f),y=axisY*thick;
    V A=o-v-u,B=o-v+u,C=o+v+u,D=o+v-u;
    quad(A,B,C,D,color*.82f,color*1.08f);
    quad(A,D,D+y,A+y,color*.57f,color*.39f);
    quad(B,C,C+y,B+y,color*.38f,color*.27f);
    quad(C,D,D+y,C+y,color*1.42f,color*1.44f);
    quad(A,B,B+y,A+y,color*.29f,color*.29f);
 }
 void bolt(V o,float r,float angle){
    rim(o,r,r,.043f,pale,1.28f,28);
    rod(o-axisY*.002f,angle,r*1.77f,r*.31f,.004f,ebony);
 }
 void gear(V o,float r,int teeth,float spin,V color,int spokes){
    // Circular pitch is shared by neighbouring wheels on a common axle plane.
    float tooth=r*pi/teeth;
    rim(o,r-.23f*tooth,r*.165f,.089f,color,1.19f,teeth*6);
    rim(o-axisY*.006f,r*.86f,.009f,.009f,pale,1.48f,teeth*5);
    for(int i=0;i<teeth;i++){
       float a=spin+tau*i/teeth;
       V center=o+polar(a)*(r+.12f*tooth);
       rod(center,a,1.04f*tooth,.85f*tooth,.069f,gleam(center,color,a,1.31f));
    }
    for(int j=0;j<spokes;j++){
       float a=spin+tau*j/spokes;
       V u=o+polar(a)*(.47f*r)+axisY*.014f;
       rod(u,a,.76f*r,.11f*r,.06f,gleam(u,color,a,1.12f));
       rod(u-axisY*.004f,a,.61f*r,.035f*r,.008f,bronze*.85f);
    }
    rim(o-axisY*.025f,r*.245f,r*.245f,.1f,color,1.3f,48);
    rim(o-axisY*.049f,r*.152f,r*.152f,.07f,ebony,.85f,36);
    bolt(o-axisY*.066f,r*.084f,spin+.65f);
 }
 // Rooftop Inventors' Fair. All dimensions in the Lantern cast's world coordinates.
 const float *extra;
 bool spinning=false;
 V coinSpace(V p){
    V center={extra[4],extra[5],extra[6]};
    float t=extra[8],a=extra[9];
    V r=p-center;
    float x=cosf(t)*r.x+sinf(t)*r.z,z=-sinf(t)*r.x+cosf(t)*r.z;
    return center+V{x,cosf(a)*r.y-sinf(a)*z,sinf(a)*r.y+cosf(a)*z};
 }
 V gold=rgb(0xffae29), cream=rgb(0xffedaf),steel=rgb(0x223151),coal=rgb(0x101627);
 // Revolved shells with two strip lights, a bevel highlight and dark reflected floor.
 void shell(V a,V b,float width,float depth,V metal,int n=28){
   V axis=(b-a).unit(),side=axis.cross(fabsf(axis.y)>.99f?V{1,0,0}:axisY).unit(),out=side.cross(axis);
   float len=sqrtf((b-a).dot(b-a))*.5f;
   auto point=[&](float u,float v){
      V p=(a+b)*.5f+axis*(len*sinf(v))+side*(width*cosf(u)*cosf(v))+out*(depth*sinf(u)*cosf(v));
      V normal=(axis*(sinf(v)/len)+side*(cosf(u)*cosf(v)/width)+out*(sinf(u)*cosf(v)/depth)).unit();
      float t=normal.z, edge=1-clamp1(normal.dot((eye-p).unit()));
      float s=.43f+.49f*t+.28f*normal.x+.33f*sq(sinf(7*t-.38f))+.28f*edge;
      float gl=shine(normal.dot({-.36f,-.81f,.46f}))+shine(normal.dot({.78f,-.61f,-.1f}));
      return project(p,metal*max(.18f,s)+cream*(.78f*gl+.32f*shine(cosf(4*t-1.2f))+.42f*edge*edge));
   };
   for(int j=0;j<n/2;j++){
     float v=j*tau/n-pi/2;auto l=point(0,v),r=point(0,v+tau/n);
     for(int k=1;k<=n;k++){
       auto c=point(k*tau/n,v),d=point(k*tau/n,v+tau/n);
       triangle(l,r,d);triangle(l,c,d);l=c;r=d;
     }
   }
 }
#include "kingfisher.h"
void bird(){
    float frame=this->k+phase;
    float k=this->k<1560?frame:this->k<1720?frame-90:this->k<1780?frame+80:frame-80;
    auto ease=[&](float a,float c){return smooth((k-a)/(c-a));};
    Avian b{};
    float take=ease(1467,1486),land=ease(1576,1617);
    float bank=sinf((k-1470)*.058f);
    b.origin={extra[0],extra[1],extra[2]};
    b.yaw=(extra[3]<0?-2.82f:-.25f)+.85f*take-.74f*land+.58f*ease(1502,1545)-.48f*ease(1570,1618)+.31f*bank*take*(1-land);
    b.pitch=.29f*take-.54f*ease(1492,1521)+.48f*ease(1565,1593)-.23f*ease(1608,1621);
    b.roll=.39f*bank*take*(1-land);
    b.spread=ease(1456,1475)*(1-ease(1599,1623));
    b.phase=(k-1471)*.438f;
    b.power=1-.89f*ease(1518,1534)*(1-ease(1542,1558));
    b.tuck=ease(1472,1489)*(1-ease(1584,1606));
    b.head=-extra[10]-.49f*b.pitch;
    b.blink=expf(-sq((k-1438)*.67f))+expf(-sq((k-1617)*.58f));
    b.look=.24f*cosf(k*.106f);
    b.tail=extra[11]*2-.51f*b.pitch;
    b.bob=-.045f*expf(-sq((k-1467)*.25f));
    b.time=k/30.f;
    for(int j=0;j<2;j++)b.feet[j]={.006f-.16f*b.tuck,j?.065f:-.065f,.225f*b.tuck};
    // Add the other story beats to the approved v24 theatre performance.
// Keep both soles on the hand or railing unless the bird is airborne.
auto beat=[&](float center,float width){return expf(-sq((k-center)/width));};
if(k<1394 || k>=1630){
    b.bob+=.006f*sinf(k*.189f);
    b.roll+=.032f*sinf(.123f*k);
    for(int blink:{117,194,333,512,553,605,657,748,843,952,1084,1143,1240,1275,1724,1816})
        b.blink+=beat(blink,1.65f);
}
if(k<360){
    // Notice Red, then tuck in as Blue pulls the glove toward his chest.
    b.look+=.29f*(ease(109,129)-ease(158,177))-.41f*ease(174,193);
    b.head+=.21f*beat(139,22)-.13f*beat(194,12);
    b.pitch+=.065f*beat(152,8)-.096f*beat(184,9);
    b.tail+=.48f*beat(194,10);
}else if(k<538){
    b.head-=.23f*beat(505,17);
    b.look-=.28f*beat(519,11);
    b.bob-=.051f*beat(537,4);
}else if(k<630){
    // A short backward hop, two listening beats and the flight back to Blue.
    float hop=ease(538,545)-ease(548,553);
    float fly=ease(584,591)-ease(599,608);
    b.bob-=.045f*beat(538,3)+.053f*beat(554,3)+.044f*beat(584,3)+.048f*beat(605,3);
    b.tuck=.57f*hop+.82f*(ease(585,591)-ease(597,603));
    b.pitch+=.18f*hop-.16f*beat(552,3)+.18f*fly-.14f*beat(604,3);
    b.spread=.41f*hop+.82f*fly;
    b.phase=(k-(k<565?543:589))*.715f;
    b.roll+=.13f*fly*sinf((k-590)*.31f);
    b.head+=.20f*beat(580,2.6)+.14f*beat(585,2.2);
    b.look+=.24f*beat(569,8);
    b.tail+=.47f*beat(553,5)-.51f*fly;
    for(int j=0;j<2;j++){
        b.feet[j].x-=.111f*b.tuck;
        b.feet[j].z+=.184f*b.tuck;
    }
}else if(k<930){
    // Inspect the receiving hand, steady the chest and absorb the handoff.
    b.look-=.38f*beat(798,24);
    b.head-=.23f*beat(817,15);
    b.roll+=.103f*beat(838,10)-.105f*beat(865,12);
    b.bob-=.031f*beat(848,7);
    b.pitch-=.093f*beat(853,12);
    b.tail+=.43f*beat(865,9);
}else if(k<1290){
    // Keep the wings folded for Red. Compensate for the lift and wrist motion.
    b.bob-=.035f*beat(992,9)+.03f*beat(1089,8)+.035f*beat(1235,4);
    b.pitch+=.12f*beat(1043,10)-.12f*beat(1235,6);
    b.yaw+=.53f*ease(1167,1200);
    b.look+=.50f*beat(1140,24)+.52f*beat(1249,17);
    b.head-=.29f*beat(1265,13);
}else if(k>=1698){
    // Fold into Blue's cheek on the last recorded chirp.
    float settle=ease(1805,1844);
    b.look-=.23f*settle;
    b.head+=.17f*beat(1839,3)-.19f*settle;
    b.pitch-=.155f*settle;
    b.blink=max(b.blink,ease(1841,1848));
    b.tail+=.3f*beat(1836,9);
}

    if(k>=462 && k<1048){
    // Two separate responses to the metal taps and a counterbalance on the glove.
    b.head+=.11f*beat(487,7)-.15f*beat(511,6)+.21f*beat(562,2.6)+.28f*beat(571,2.8)-.19f*beat(605,3);
    b.tail+=.27f*beat(564,3)+.32f*beat(573,3)-.28f*beat(609,5);
    b.look+=.27f*beat(659,11)-.31f*beat(741,9)+.26f*beat(770,13)-.17f*beat(836,6);
    b.pitch+=.11f*beat(799,8)-.09f*beat(850,5)+.063f*beat(864,7);
    b.roll+=.086f*beat(939,5)-.082f*beat(953,5);
    b.bob-=.033f*beat(960,4)+.04f*beat(987,4);
    b.head-=.18f*beat(992,6);
}
if(k<462 || k>=1062){
    b.look+=.25f*beat(413,7)-.23f*beat(443,8)+.31f*beat(1095,12)-.37f*beat(1139,10);
    b.head+=.16f*beat(1224,5)-.21f*beat(1241,6)+.24f*beat(1272,8);
    b.tail+=.28f*beat(1247,8)-.29f*beat(1467,6)+.31f*beat(1626,6);
    b.bob-=.029f*beat(1237,5)+.04f*beat(1623,4);
    b.pitch+=.072f*beat(1479,6)-.063f*beat(1619,5)+.06f*beat(1631,5);
    b.head+=.18f*beat(1575,12)-.129f*beat(1625,6)+.115f*beat(1723,9);
    b.look-=.28f*beat(1604,9)+.2f*beat(1785,8);
    b.roll+=.047f*beat(1627,5)-.074f*beat(1833,10);
}
#include "../bill.h"
if(frame<630 || (frame>=1048 && frame<1560)){
    bool fair=frame<630;
    b.yaw=fair?-.35f:-2.72f;
    b.head=.051f*sinf(frame*.13f)+.26f*beat(58,7)-.19f*beat(103,5)+.13f*beat(156,8)
     +.24f*beat(265,7)+.17f*beat(553,6)-.15f*beat(627,5)+.19f*beat(1269,6)+.23f*beat(1301,6)-.12f*beat(1393,5);
    b.look=.11f*sin(frame*.087f)-.53f*(ease(33,48)-ease(63,79))+.57f*(ease(59,73)-ease(106,119))
      -.46f*beat(253,15)+.31f*beat(470,11)-.68f*beat(550,12)+.32f*beat(591,10)+.5f*beat(1266,10)+.47f*beat(1316,13);
    b.pitch=.018f*sinf(frame*.18f)-.083f*beat(19,6)-.096f*beat(104,5)-.07f*beat(273,5)-.09f*beat(626,6)-.08f*beat(1310,5);
    b.tail=.14f*sinf(frame*.21f)+.36f*beat(117,9)+.44f*beat(490,8)+.28f*beat(1376,6);
    b.roll=.019f*sinf(frame*.117f)+.08f*beat(145,11)-.09f*beat(254,8)+.083f*beat(1284,7);
    b.blink=0;
    for(int ix:{29,116,168,226,304,397,514,604,1085,1185,1252,1375,1433})b.blink+=beat(ix,1.45);
    b.bob=.006f*sinf(frame*.22f)-.027f*beat(102,5)-.033f*beat(270,4)-.023f*beat(628,5)-.024f*beat(1311,5);
    b.spread=.17f*beat(18,19)+.11f*beat(475,9);
    b.phase=1.15f;b.power=1;b.tuck=0;
    if(frame>1530){
        float t=smooth((frame-1546)/19);
        b.spread=t;b.phase=(frame-1561)*.438f;
        b.bob-=.045f*expf(-sq((frame-1557)*.25f));
    }
    b.feet[0]={.006f,-.065f,0};b.feet[1]={.006f,.065f,0};
}
if(frame>=630 && frame<780){
    b.spread=.63f*(ease(703,717)-ease(736,752));
    b.phase=(k-705)*.657f;
    b.pitch-=.139f*beat(719,4);
}
// Step onto the receiving glove. Shift weight while the other foot stays planted.
if(frame>=717 && frame<887){
    b.feet[0].z+=.049f*beat(835,3.8);
    b.feet[1].z+=.042f*beat(854,4.2);
    b.spread+=.29f*(ease(826,842)-ease(845,865));
    b.phase=1.27f-.91f*beat(848,7);
    b.roll-=.076f*beat(831,6);
    b.pitch+=.068f*beat(839,5)+.083f*beat(858,7);
    b.head+=.15f*beat(865,8);
    b.tail-=.31f*beat(841,7);
}
if(frame>=1655 && frame<1720){
    // Let the wing tips brake beyond touchdown. Tuck them after the legs yield.
    b.spread+=.23f*(ease(1595,1616)-ease(1619,1629));
    b.pitch+=.074f*beat(1613,5)-.036f*beat(1621,4);
    b.tail+=.34f*beat(1612,6)-.22f*beat(1623,4);
    b.bob-=.021f*beat(1620,3);
    b.feet[1].z+=.037f*beat(1616,2)*(1-ease(1616,1618));
}

b.beak=speech[this->k];
b.gap=ease(53,63)-ease(99,104)+ease(560,570)-ease(623,628);
for(int j:{266,273,1300,1308})b.gap+=beat(j,2.1);
b.gap+=.68f*(ease(274,279)-ease(297,301)+ease(1310,1315)-ease(1359,1364))+.32f*b.beak;
b.signal=(frame>225&&frame<315)||(frame>1292&&frame<1370);
subject=2; kingfisher(b);subject=0;

}
 void coin(){
   V o={extra[4],extra[5]-.017f,extra[6]},sil=rgb(0xd4eeff);
   rim(o,.166,.166,.036,sil,1.2);
   rim(o-axisY*.004f,.158,.012,.01,sil,1.67);
   rim(o-axisY*.006f,.128,.005,.01,steel);
   for(int j=0;j<44;j++){
      V c=o+polar(tau*j/44)*.138f-axisY*.008f;
      rim(c,.004,.004,.01,cream,2,10);
   }
   // A struck relief of the same bird, surrounded by a milled rim.
   auto relief=[&](float x,float z,float y=.0f){return o+V{x,-.009f-y,z};};
   for(float offset:{.0f,.0035f}){
     V c=offset==0?sil*1.25f:ink;
     auto f=[&](float x,float z){return relief(x,z+offset,offset);};
     for(int j=0;j<5;j++){
        float t=j*.25f;
        V a=f(-.013,-.031),b=f(-.106f+.096f*t,.026f+.080f*t);
        tube(a,b,.011f,c);
     }
     tube(f(-.094,-.055),f(.018,-.021),.014,c);
     tube(f(.018,-.021),f(.062,.029),.02,c);
     tube(f(.06,.036),f(.103,.029),.009,c);
     rim(f(.062,.032),.026,.026,.003,c,1.26,42);
   }
   rim(relief(.071,.051,.027),.008,.008,.003,pale,1.7,22);
   for(int j=0;j<7;j++){
      V c=relief(0,0,.005)+polar(pi+(j-3)*.174f)*.103f;
      rim(c,.005,.005,.003,steel,1,12);
   }
 }
 unsigned int seed;
 float rnd(){seed=seed*1664525+1013904223;return (seed>>8)*(1.f/16777216);}
 void city(){
   seed=123;
   for(int j=0;j<3;j++)for(int k=-10;k<=10;k++){
     float x=k*(2.4f+j*.64f)+.7f,y=10.f+10*j+3*rnd(),z=.62f+(.34f+j*.21f)*14*rnd();
     float w=1.1f+rnd()*1.12f;
     V shade=(scene<2?rgb(0x463353):rgb(0x11162e))*(.64f+.45f*rnd())+(scene<2?rgb(0x412026):rgb(0x0b1124))*j;
     block({x,y+1,z*.5f-4},{w,2,z+8},shade);
     int tiers=1+int(rnd()*3);
     for(int t=0;t<tiers;t++){
       float dx=w*(.8f-.21f*t);
       block({x,y+1,z+.25f},{dx,dx,.5},shade);
       block({x,y+1,z+.47f},{dx+.09f,dx+.09f,.046},shade*1.56f);
       if(tiers==3)for(int l=-1;l<=1;l++)
         block({x+.124f*l,y+1-dx*.5f,z+.24f},{.043,.02,.43},brass);
       z+=.5f;
     }
     if(tiers>1){
       tube({x,y+1,z},{x,y+1,z+1.4f},.038,shade);
       block({x,y+1,z+1.4f},{.089,.08,.12},rgb(0xff6541));
     }
     for(float a=x-w*.42f;a<x+w*.42f;a+=.265f)for(float b=-5;b<z-.5f*tiers-.32f;b+=.38f){
       if(rnd()<.45)continue;
       V col=(rnd()>.79f?rgb(0x83caff):rgb(0xffbc68))*(.33f+rnd()*.84f);
       quad({a,y-.01f,b},{a+.116f,y-.01f,b},{a+.116f,y-.01f,b+.182f},{a,y-.01f,b+.182f},col,col*.79f);
     }
   }
 }
 void festoon(float depth,float height,float slope,bool flags){
   auto cord=[&](float x){return V{x,depth,height+x*slope+.087f*x*x+.052f*sinf(k*.083f+1.54f*x)};};
   for(float x=-6;x<=6;x+=.14f)tube(cord(x),cord(x+.14f),.014,coal);
   for(float x=-6;x<=6;x+=flags?.53f:.66f){
     V a=cord(x);
     if(flags){
       V col=rnd()>.42f?rgb(0xd63d40):rgb(0xffac3c);
       V b=cord(x+.42f),c=a+V{.072f+.124f*sinf(k*.17f+x),.14f+.147f*cosf(k*.18f+x),-.423f+.032f*sinf(k*.21f+3*x)},d=(a+b)*.5f-axisY*.03f;
       triangle(project(a,col),project(d,col*.62f),project(c,col*1.2f));
       triangle(project(b,col),project(d,col*1.1f),project(c,col*.59f));
     }else{
       block(a-V{0,0,.065},{.071,.063,.139},bronze);
       rim(a-V{.04f*sin(k*.082f+x),.05,.199},.074,.074,.076,cream,2.58,22);
     }
   }
 }
 void fair(){
   for(int j=-6;j<=6;j++){
     float x=1.16f*j;
     block({x,2.43,.72},{.098,.135,1.44},coal);
     block({x,2.43,1.36},{.144,.168,.125},brass);
     for(float a:{.58f,-.58f})tube({x,2.43,1.23},{x+a,2.43,.21},.024,bronze);
     if(abs(j)==2){
       tube({x,2.46,1.41},{x,2.46,6.07},.049,bronze);
       shell({x,2.46,6.01},{x,2.46,6.39},.127,.127,gold);
     }
   }
   for(float z:{.25f,1.42f})tube({-7,2.43,z},{7,2.43,z},.057,brass);
   festoon(3,4.96,-.29,true);festoon(2.45,5.26,.32,false);festoon(6,4.27,-.29,false);
 }
 void girder(float x,float y,float z,float top){
   V blue=rgb(0x385079);
   for(float u:{x-.23f,x+.23f}){
      block({u,y,(top+z)*.5f},{.135,.49,top-z},steel);
      block({u,y-.25f,(top+z)*.5f},{.19,.045,top-z},blue);
      block({u-.065f,y-.29f,(top+z)*.5f},{.018,.024,top-z},brass);
   }
   for(float b=z;b<top;b+=1.32f){
     for(float t:{-.23f,.23f}){
       tube({x+t,y,b},{x-t,y,b+1.32f},.057,blue);
       bolt({x+t,y-.30f,b},.044,.5);
     }
     block({x,y-.23f,b},{.67,.068,.12},steel);
   }
 }
 void lift(){
   for(float d:{-1.f,1.f}){
     girder(d*2.14f,1.32,0,7.4);
     for(float x:{d*1.41f,d*1.76f}){
       tube({x,1.42,0},{x,1.42,7},.044,brass);
       for(int j=0;j<48;j++)rim({x,1.29f,j*.17f+fmodf(extra[14],.17f)},.068,.024,.063,bronze,1,18);
     }
     V o={1.59f*d,1.19,4.85};
     gear(o,.538,28,.51f+d*extra[14]*1.92f,brass,8);
     rim(o-axisY*.06,.20,.20,.07,steel);
     bolt(o-axisY*.082,.093,.2);
     V lamp={d*1.89f,1.05,4.12};
     block(lamp,{.23,.27,.58},bronze);block(lamp-axisY*.14,{.14,.13,.44},cream*1.9);
   }
   for(float x=-1.58f;x<1.61f;x+=.399f){
     for(float z=0;z<4.39;z+=1.1f)for(float t:{-.39f,.39f})
        tube({x+(x<0?-1:1)*extra[13],1.69,z},{x+t+(x<0?-1:1)*extra[13],1.69,z+1.1f},.029,steel*1.37);
   }
   for(float d:{-1.f,1.f}){
     float x=d*(.094f+extra[13]);
     block({x,1.59,2.19},{.119,.135,4.38},steel);
     block({x,1.51,2.19},{.024,.045,4.38},bronze);
     tube({x+.136f*d,1.32,1.51},{x+.136f*d,1.32,2.12},.047,pale);
     for(float z:{1.51f,2.12f})block({x+.069f*d,1.42,z},{.24,.22,.084},brass);
   }
   for(float z:{.14f,4.47f,5.8f}){
     block({0,1.75,z},{6,.53,.29},steel);
     block({0,1.44,z},{6,.105,.04},brass);
   }
   if(k>=950&&k<1009){
      float gap=extra[13]+.225f;
      for(float d:{-1.f,1.f}){
        float x=d*gap;
        tube({x,-.17f,.086f},{x,-.17f,1.77f},.049f,brass);
        for(float z:{.15f,1.47f})block({x+d*.664f,-.167f,z},{1.34f,.073f,.062f},brass);
        for(int j=0;j<5;j++)tube({x+d*.244f*j,-.18f,.19f},{x+d*.244f*(j+1),-.18f,1.462f},.022,steel*1.7f);
      }
   }
   float z=extra[14];
   block({0,.79f,z-.133f},{2.86,1.83,.25},steel);
   block({0,-.14f,z-.08f},{2.88,.04,.075},brass);
   if(k>=930 && k<1048) block({.279,.33f,z+.024f},{.45,.47,.065},pale);
   if(k<980)block({0,2.75,6.61},{12,1,1.6},coal);
 }
 void theatre(float y,float base){
   // Pleated velvet drapes, brass proscenium, marquee and apron.
   for(float d:{-1.f,1.f}){
     for(int j=0;j<200;j++){
        auto pleat=[&](int k,float t){
           float a=k*.024f;
           return V{d*(1.03f+a+1.11f*sinf(t*2.25f)),y+.16f*cosf(a*16)+.3f*t,base+6.5f*(1-t)};
        };
        auto velvet=[&](int k){return rgb(0xc71e36)*(.50f+.44f*sinf(k*.384f)+.054f*sinf(k*.768f));};
        quad(pleat(j,0),pleat(j+1,0),pleat(j+1,1),pleat(j,1),velvet(j),velvet(j+1));
     }
     for(int n=0;n<2;n++){
       auto pos=[&](float t){return V{d*(2.33f+n*.15f)*cosf(t),y-.35f,base+3.38f+(2.33f+n*.15f)*sinf(t)};};
       for(int j=0;j<60;j++)tube(pos(j*pi/120),pos((j+1)*pi/120),.045,brass);
       tube(pos(0),pos(0)-V{0,0,3.38},.045,brass);
       if(n)continue;
       for(int j=0;j<15;j++)rim(pos(j*pi/30)-axisY*.08,.054,.054,.078,cream,2.39,20);
       for(int j=1;j<14;j++)rim(pos(0)-V{0,.08f,j*.25f},.054,.054,.078,cream,2.39,20);
     }
   }
   // Crown rail carries both curtains and masks their top edges.
   block({0,y,base+6.74f},{13,.71,.62},coal);
   for(float z:{6.45f,6.56f,6.92f})block({0,y-.401f,base+z},{13,.095,.052},brass);
   for(int i=-19;i<=19;i++){
     rim({i*.342f,y-.444f,base+6.75f},.057,.057,.025,cream,2,24);
   }
   for(float d:{-1.f,1.f}){
     for(int j=0;j<48;j++){
       auto curve=[&](int k){float t=k/48.f;return V{d*t*3.21f,y-.31f,base+6.43f-.51f*sinf(t*pi)};};
       V a=curve(j),b=curve(j+1);
       quad(a,b,{b.x,b.y,base+6.45f},{a.x,a.y,base+6.45f},rgb(0xaa1726)*(.7f+.33f*sinf(j)),rgb(0xaa1726)*(.7f+.33f*sinf(j+1)));
       tube(a,b,.036,brass);
     }
   }
   if(base>0){
     float lip=scene==4?2.62f:6.41f;
     block({0,lip+1.81f,base-.227f},{13,3.61,.45},steel);
     for(float z:{.04f,.37f})block({0,lip-.028f,base-z},{13,.074,.052},brass);
     for(float x=-6;x<6;x+=.33f)rim({x,lip-.059f,base-.211f},.046,.046,.042,cream,2.15,22);
     for(float x:{-2.48f,2.48f}){
        girder(x,lip+.5,-1,base-.18);
        tube({x,lip+.44f,0},{-x,lip+.44f,base-.39f},.086,steel*1.4);
     }
   }
 }
 void set(){
   city();
   if(scene<2)fair();
   if(k<630){
      subject=3;
      block({0,-.68f,1.419f},{5.45f,1.10f,.12f},oak,true);
      block({0,-1.232f,1.411f},{5.45f,.028f,.028f},brass);
      for(float d:{-1.f,1.f}){
         tube({d*1.83f,-.69f,0},{d*1.83f,-.69f,1.406f},.079f,bronze);
         block({d*.381f,-.89f,1.715f},{.067f,.083f,.48f},bronze);
         tube({d*.38f,-1.01f,1.49f},{d*.38f,-.75f,1.49f},.04f,brass);
      }
      block({0,-.89f,1.977f},{1.18f,.27f,.086f},enamel);
      block({0,-1.033f,2.00f},{1.18f,.015f,.022f},pale);
      block({0,-1.056f,1.71f},{.935f,.044f,.39f},brass);
      block({0,-1.083f,1.71f},{.9f,.018f,.36f},coal);
      for(float d:{-1.f,1.f})bolt({.425f*d,-1.099f,1.711f},.017f,0);
      for(int n=0;n<3;n++)tube({-1.43f,-.96f+n*.11f,1.52f},{-.94f,-.96f+n*.11f,1.52f},.027f,n==1?pale:steel);
      float t=smooth((k-24.f)/25.f);
      V tip=V{-.044f,-1.117f,2.37f}*(1-t)+V{-.85f,-1.01f,1.53f}*t;
      V handle=V{-.27f,-1.48f,2.31f}*(1-t)+V{-.489f,-1.08f,1.54f}*t;
      tube(tip,handle,.016f,rgb(0xe4efff));
      V dir=(handle-tip).unit();
      tube(handle-dir*.14f,handle+dir*.088f,.049f,bronze);
      tube(handle-dir*.115f,handle-dir*.092f,.051f,pale);
      tube(handle+dir*.055f,handle+dir*.071f,.051f,pale);
      if(k<36)bolt({-.044f,-1.114f,2.37f},.035f,k*.19f);
      subject=0;
   }
   if(scene==3){
      subject=3;
      V mic={-1.313f,-.783f,2.87f};
      tube({-1.71f,-.663f,.012f},{-1.71f,-.663f,2.48f},.026f,steel);
      tube({-1.71f,-.663f,2.48f},mic,.031f,bronze);
      shell(mic-V{.155f,0,.084f},mic+V{.155f,0,.084f},.112f,.111f,steel);
      for(int i=-2;i<=2;i++){
         V v=mic+V{.024f*i,-.11f,.011f*i};
         tube(v-V{-.034f,0,.065f},v+V{-.034f,0,.065f},.005f,pale);
      }
      subject=0;
   }
   if(scene==2)lift();
   if(scene==3)theatre(2.24,0);
   if(scene>=4){
     theatre(scene==4?5.53f:9.32f,extra[7]);
     if(scene==4)for(float d:{-1.f,1.f})girder(d*3.36f,2.88,0,9.2);
   }
   if(extra[0]<20)bird();
 }
