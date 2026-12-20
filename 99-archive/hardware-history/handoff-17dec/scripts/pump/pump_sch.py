import sys
pre=open('/tmp/fypdraw/ctrl/sch.py').read().split("text(W/2,34,")[0].replace('c.setTitle("automatic control schematic wiring diagram")','c.setTitle("pump schematic wiring diagram")')
exec(pre)
text(W/2,34,"FYP mushroom chamber - pump schematic wiring diagram (sensor ESP32 + relay CH3 + SHX-150 pump)",15,TXT,"c","Helvetica-Bold")
text(W/2,52,"Rev A, 15 Dec 2026. Wiring used in the pump test (PASSED). Code: sensorcode\\automatic_control_code.",8.5,NOTE,"c")
# U1
box(70,150,250,470,"U1  NodeMCU-32S","sensor ESP32 (USB to laptop, COM5)")
u={}
for n,y in [("5V (VIN)",200),("GND",240),("GPIO23",320)]: u[n]=pin(250,y,n,"r")
text(160,420,"Other relay and sensor",7.5,NOTE,"c"); text(160,432,"pins not shown",7.5,NOTE,"c")
# K1
box(420,150,600,470,"K1  relay module, channel 3","SRD-05VDC-SL-C, jumper S3 = Com-High")
k={}
for n,y in [("DC+",200),("DC-",240),("IN3",320)]: k[n]=pin(420,y,n,"l")
line([u["5V (VIN)"],k["DC+"]],P5,1.6); text(335,195,"5 V coil supply (bench)",7,NOTE,"c")
line([u["GND"],k["DC-"]],GND,1.6)
line([u["GPIO23"],k["IN3"]],SIG,1.6); text(335,315,"pump command (HIGH = ON)",7,NOTE,"c")
# relay contact symbol
kc={}
for n,y in [("NO3",300),("COM3",340),("NC3",380)]: kc[n]=pin(600,y,n,"r",24)
text(628,383,"not used",6.5,NOTE)
# PSU2
box(420,560,600,700,"PSU2  5 V DC supply","separate bench supply for the pump")
pp=pin(600,600,"+5 V","r",24); pm=pin(600,660,"0 V (-)","r",24)
# + path: PSU + -> F4 -> COM3
line([pp,(700,600),(700,340),kc["COM3"]],P5,1.6)
c.setStrokeColor(P5); c.setFillColor(white); c.rect(695,Y(484),10,28,stroke=1,fill=1); text(716,466,"F4  2 A fuse",7,NOTE); text(716,477,"(recommended for the chamber,",6.5,NOTE); text(716,487,"not fitted in the bench test)",6.5,NOTE)
# NO3 -> pump +
xp=900; xr=xp-90
line([kc["NO3"],(xr,300),(xr,430),(xp-60,430)],P12,1.6); text(705,295,"switched +5 V",7,NOTE,"c")
box(xp-60,400,xp+60,540,"M4  pump","SHX-150, brushless DC")
text(xp-54,433,"+ red",7.5,TXT); text(xp-54,523,"- black",7.5,TXT)
text(xp,465,"4.5-12 V, 0.5-5 W",7,NOTE,"c"); text(xp,477,"run at 5 V",7,NOTE,"c")
line([(xp-60,520),(xr,520),(xr,660),pm],GND,1.6)
xd=1010
dot(xr,350,P12); line([(xr,350),(xd,350)],P12,1.2)
dot(xr,600,GND); line([(xr,600),(xd,600)],GND,1.2)
diode(xd,350,600,"D1  1N4007 (stripe to +)")
text(xd+12,490,"flyback diode, reverse",6.5,NOTE); text(xd+12,500,"biased while pumping",6.5,NOTE)
rows=[("Item","Value"),("Relay channel","CH3, IN3 = GPIO23"),("Pump supply","5 V separate supply"),("Pump current","about 0.1-0.4 A at 5 V"),
      ("Pulse (auto)","5 s when soil < 60 %, then 10 min lockout"),("Manual","P = 5 s, P<n> = n s (1-30), P0 = stop")]
tx,ty=70,520
text(tx,ty,"Pump channel data",9,TXT,"l","Helvetica-Bold")
for r,(a,b) in enumerate(rows):
    text(tx,ty+18+r*15,a,7.5,NOTE if r==0 else TXT,"l","Helvetica-Bold" if r==0 else "Helvetica")
    text(tx+95,ty+18+r*15,b,7.5,NOTE if r==0 else TXT,"l","Helvetica-Bold" if r==0 else "Helvetica")
notes=["NOTES",
"1. The relay contact (COM3-NO3) breaks the + side of the pump. NO is used, so the pump is OFF if the ESP32 or the 5 V coil supply fails.",
"2. D1 sits across the pump: stripe (cathode) on the + wire, plain end on the - wire. It clamps the motor's voltage spike when the relay opens. If reversed, it shorts the supply.",
"3. The pump supply is isolated from the ESP32 by the relay contacts, so PSU2 0 V does not have to be joined to the ESP32 GND.",
"4. The pump body is submersible; wire joints, the breadboard and the electronics must stay dry and above the water level.",
"5. Bench test only: the relay coil supply (DC+) comes from the ESP32 5V pin. In the chamber it comes from the 5 V buck converter, and F4 is fitted."]
for i,t in enumerate(notes): text(70,740+i*15,t,8 if i else 9,NOTE if i else TXT,"l","Helvetica-Bold" if i==0 else "Helvetica")
c.save()
