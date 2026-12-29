// Include inside the studio rasterizer Stage. +X is forward, +Y is the left wing.
// origin is the support point between the feet. Each wing has its own shoulder,
// elbow and wrist. Pitch, bank and head turn are angles in radians.
struct Avian {
 V origin,feet[2];
 float gap,signal,beak;
 float yaw,pitch,roll,spread,phase,head,look,blink,bob,tuck,tail,time,power;
};
void kingfisher(const Avian& b){
 const float tau=6.283185307f;
 const V gold=rgb(0xffb238),light=rgb(0xffdc81),copper=rgb(0xc27026),ink=rgb(0x152335),
         blue=rgb(0x126286),iris=rgb(0x29e3ed),white=rgb(0xfff8da);
 V X{1,0,0},Y{0,1,0},Z{0,0,1};
 auto turn=[](V v,V n,float a){return v*cosf(a)+n.cross(v)*sinf(a)+n*(n.dot(v)*(1-cosf(a)));};
 auto mix=[](V a,V c,float s){return a+(c-a)*s;};
 V pivot{0,0,.356f};
 auto body=[&](V v){return turn(turn(v,Y,-b.pitch),X,b.roll);};
 auto local=[&](V v){return pivot+Z*b.bob+body(v-pivot);};
 auto world=[&](V v){return b.origin+turn(v,Z,b.yaw);};
 // Large soft boxes, sunset rim and blue skylight reflected across convex surfaces.
 auto lit=[&](V p,V n,V col,float ao){
    V view=(eye-p).unit(),r=n*(2*n.dot(view))-view;
    float fres=sq(1-clamp1(n.dot(view)));
    float diff=clamp1(.48f+.47f*n.z-.32f*n.y+.17f*n.x);
    if(mode){
    float spec=shine(r.dot({-.51f,-.52f,.685f}));
    float band=smooth((r.z-.24f)*14)-smooth((r.z-.43f)*14);
    float lit=diff>.78f?1.08f:diff>.52f?.98f:diff>.26f?.80f:.58f;
    return col*(lit*ao)+V{7,5,10}+V{55,49,32}*(.56f*band+.72f*spec)+V{20,34,46}*fres;
    }
    float band=smooth((r.z+.23f)*7)-smooth((r.z-.21f)*10);
    float strip=shine(r.dot({-.51f,-.52f,.685f})),soft=shine(r.dot({.77f,-.51f,.384f}));
    float rim=shine(r.dot({-.44f,.86f,.258f}));
    float sky=clamp1(r.z);
    V value=col*(.40f+.49f*diff+.21f*sky-.23f*band)
        +V{236,163,73}*(rim+.30f*fres)+V{45,76,124}*(.34f*sky+.46f*fres)
        +V{146,151,156}*(strip+.61f*soft)+V{66,50,36}*sq(clamp1((r.z-.58f)*4));
    return value*(ao*.94f);
 };
 // Closed swept ellipsoids. A taper shifts mass toward the feather base.
 auto shell=[&](V a,V c,V side,float width,float thick,V color,int N,float taper=0,float ao=1){
    V d=c-a,axis=d.unit(),normal=axis.cross(side).unit(),u=normal.cross(axis);
    float l=sqrtf(d.dot(d))*.5f;
    V mid=world((a+c)*.5f);
    axis=turn(axis,Z,b.yaw);u=turn(u,Z,b.yaw);normal=turn(normal,Z,b.yaw);
    Projected prev[81],row[81];
    for(int j=0;j<=N/2;j++){
       float lat=tau*(float(j)/N-.25f),v=sinf(lat),cs=cosf(lat),scale=1-taper*v;
       for(int i=0;i<=N;i++){
          float az=tau*i/N,ca=cosf(az),sa=sinf(az);
          V p=mid+axis*(v*l)+(u*(width*ca)+normal*(thick*sa))*(cs*scale);
          V n=(axis*((v*scale+taper*cs*cs)/l)+(u*(ca/width)+normal*(sa/thick))*cs).unit();
          row[i]=project(p,lit(p,n,color,ao));
          if(i&&j){triangle(prev[i-1],row[i-1],row[i]);triangle(prev[i-1],row[i],prev[i]);}
       }
       copy(row,row+N+1,prev);
    }
 };
 auto ball=[&](V p,float r,V col,int n=18){shell(p-Z*r,p+Z*r,X,r,r,col,n);};
 auto rod=[&](V p,V q,float r,V col,int n=16){
    shell(p,q,fabsf((q-p).unit().z)<.9f?Z:X,r,r,col,n);
 };
 auto plate=[&](V p,V dir,float r,float depth,V col,int n=32){
    shell(p-dir*depth,p+dir*depth,fabsf(dir.z)<.92?Z:X,r,r,col,n);
 };
 auto bone=[&](V a,V c,float r,V col){rod(a-(c-a).unit()*r,c+(c-a).unit()*r,r,col);};
 float open=b.spread;
 // Paired legs. Solve the hock behind the ankle instead of stretching the shin.
 for(int j=0;j<2;j++){
    float s=j?1:-1;
    V hip=local({-.015f,s*.091f,.29f}),ankle=b.feet[j]+Z*.037f;
    V along=ankle-hip;
    V hock=(ankle+hip)*.5f-(X-along.unit()*along.unit().x).unit()*sqrtf(max(.0001f,.0289f-.25f*along.dot(along)));
    bone(hip,hock,.030f,copper);bone(hock,ankle,.019f,gold);
    ball(hock,.031f,light);ball(ankle,.027f,copper);
    V foot=turn(X,Y,b.tuck*2.1f);
    V sole=ankle+turn(Z,Y,b.tuck*2.1f)*(-.022f);
    shell(sole-foot*.048f,sole+foot*.096f,Y,.039,.015,gold,22);
    for(int i=-1;i<=1;i++){
       V tip=sole+foot*(.135f-.018f*abs(i))+Y*(i*.057f);
       rod(sole,tip,.013f,light);
    }
 }
 for(int i=-3;i<=3;i++){
    V root=local({-.185f,.016f*i,.375f});
    V tip=local({-.667f+.015f*abs(i),(.047f+.023f*open)*i,.474f+.086f*b.tail-.007f*i*i});
    shell(root,tip,body(Y),.048,.026,i%2?gold:light,22,.32);
 }
 shell(local({-.39f,0,.388f}),local({.30f,0,.338f}),body(Y),.202,.202,gold,60,-.18);
 shell(local({.049f,0,.30f}),local({.195f,0,.632f}),body(Y),.151,.175,light,40);
 // Paired brass shutters slide apart on the visible breastplate.
 for(int side:{-1,1}){
    V dir=body(V{.25f,.97f*side,0}.unit()),u=body(V{.97f,-.25f*side,0}.unit()),v=body(Z);
    V ctr=local({.149f,.166f*side,.36f});
    plate(ctr,dir,.098,.025,copper);
    plate(ctr+dir*.019f,dir,.086,.019,ink);
    V lamp=b.signal?rgb(0x51fafa):rgb(0xff5239);
    plate(ctr+dir*.035f,dir,.061,.013,lamp);
    for(int m:{-1,1}){
       V p=ctr+dir*.054f+u*(m*(.032f+.049f*b.gap));
       shell(p-v*.073f,p+v*.073f,u,.032,.012,light,22);
       rod(p+dir*.012f-v*.043f,p+dir*.012f+v*.043f,.005f,copper,10);
    }
    for(int j:{-1,1})rod(ctr+v*(j*.068f)+dir*.047f-u*.067f,ctr+v*(j*.068f)+dir*.047f+u*.067f,.006f,gold);
 }

 // Stabilized gaze, polished eye lenses, eyelids and a three-dimensional split bill.
 V neck=local({.164f,0,.495f});
 auto headAxis=[&](V v){return turn(turn(turn(v,Y,-b.head),X,b.roll*.28f),Z,b.look);};
 auto h=[&](float x,float y,float z){return neck+headAxis({x,y,z});};
 V hz=headAxis(Z),hy=headAxis(Y),hx=headAxis(X);
 shell(h(.046,0,-.088),h(.046,0,.31),hx,.212,.192,gold,68);
 for(int j=-1;j<=1;j++){
    shell(h(.036,.045*j,.243),h(-.199-.038*(j==0),.082*j,.403-.048*abs(j)),hy,.043,.043,j?gold:light,28,.39);
 }
 for(int j:{-1,1}){
    V n=headAxis(V{.493f,.868f*j,.05f}.unit()),o=h(.141f,.142f*j,.138f);
    plate(o,n,.097,.034,copper,44);plate(o+n*.012,n,.089,.033,light,44);
    auto lens=[&](float offset,float r,float depth,V col){
        V p=o+n*offset;
        shell(p-n*depth,p+n*depth,hz,r*(1-.973f*b.blink),r,col,44);
    };
    lens(.031,.078,.027,ink);lens(.051,.055,.016,iris);lens(.062,.043,.012,rgb(0x060f20));
    if(b.blink<.6f){
       ball(o+n*.074f+hz*.021f-hx*.009f,.013,white);
       ball(o+n*.074f-hz*.014f+hx*.012f,.006,white);
    }
 }
 shell(h(.197,0,.083),h(.456,0,.045),hy,.077,.055,light,36,.73);
 shell(h(.204,0,.036-.013*b.beak),h(.437,0,.039-.069*b.beak),hy,.067,.031,copper,32,.67);
 for(int j:{-1,1}){
    ball(h(.298,.052*j,.088),.009,copper);
 }
 // Unfold each wing from the flank. The outer pinion trails the shoulder beat.
 for(float side:{-1.f,1.f}){
    float phase=b.phase+(side*.25f*b.roll);
    float lift=.19f+.84f*b.power*cosf(phase);
    float curl=.39f*b.power*sinf(phase-.13f);
    float sweep=.26f+.20f*b.power*sinf(phase);
    V across=Y*side;
    auto hinge=[&](float angle,float back){
       return turn(across,X,angle*side)*cosf(back)-X*sinf(back);
    };
    V socket={.054f,side*.181f,.384f};
    V elbow=socket+hinge(lift,.26f)*.276f;
    V wrist=elbow+hinge(lift+curl,-.35f+sweep*.45f)*.333f;
    V outer=hinge(lift+curl+.25f*b.power*sinf(phase-.52f),sweep);
    for(int k=0;k<13;k++){
       float t=k/12.f,g=smooth((t-.32f)*1.48f);
       V root=mix(socket,elbow,min(1.f,t*2));
       if(t>.5f)root=mix(elbow,wrist,2*t-1);
       V tip=root+outer*(.04f+.59f*g)-X*(.492f-.392f*g)-Z*(.05f+.092f*b.power*sinf(phase)*g);
       V start=local(mix(socket+Z*(.064f*t-.039f),root,open));
       V end=local(mix({-.316f-.19f*t,side*(.11f+.07f*t),.222f+.293f*t},tip,open));
       V width=body(mix(Z, (t<.48f?hinge(lift,.26f):outer)+X*.92f,open));
       float r=(.046f+.026f*open)*(1-.17f*t);
       shell(start,end,width,r,.023f,k%2?gold:light,26,.24f,.84f+.16f*t);
       V top=(end-start).unit().cross(width).unit();
       if(top.dot(body(mix(across,Z,open)))<0)top=top*(-1);
       V cap=mix(start,end,.78f)+top*.015f;
       rod(cap,mix(start,end,.96f)+top*.008f,.009f,k%2?blue:ink,12);
       rod(start+top*.021f,mix(start,end,.84f)+top*.013f,.0045f,copper,10);
    }
    for(int k=0;k<8;k++){
       float t=k/7.f;
       V joint=t<.5f?mix(socket,elbow,t*2):mix(elbow,wrist,t*2-1);
       V cover=mix({.079f,side*.203f,.346f+.106f*t},joint+Z*.022f,open);
       V tip=mix({-.255f-.103f*t,side*.20f,.251f+.21f*t},joint-X*(.30f-.102f*t)+Z*.023f+outer*.09f,open);
       shell(local(cover),local(tip),body(mix(Z,hinge(lift,.24f),open)),.051f+.018f*open,.037,k%2?gold:light,24,.27);
    }
    V axle=body(across),center=local(socket)+axle*.064f;
    plate(center,axle,.113,.036,copper);
    plate(center+axle*.016f,axle,.101,.028,ink);
    plate(center+axle*.033f,axle,.073,.016,light);
    plate(center+axle*.041f,axle,.057,.015,blue);
    for(int k=0;k<12;k++){
       float t=k*tau/12.f+b.time*1.82f;
       V radial=body(Z*cosf(t)+X*sinf(t));
       bone(center+axle*.04f+radial*.061f,center+axle*.04f+radial*.084f,.009,light);
       if(k%3==0)bone(center+axle*.056f,center+axle*.056f+radial*.062f,.008,light);
    }
    for(int i=0;i<6;i++){
       float t=i*tau/6.f;
       ball(center+axle*.028f+body(X*cosf(t)+Z*sinf(t))*.095f,.008f,light,12);
    }
    plate(center+axle*.059f,axle,.032,.013,gold);
    ball(center+axle*.072f,.021,iris);
    ball(center+axle*.091f+body(Z)*.006f,.006f,white,12);
 }
}
