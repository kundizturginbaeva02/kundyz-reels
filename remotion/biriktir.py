# python3 biriktir.py сахна_бумасы алдыңғы_бума жазу_бумасы нәтиже.mp4 : көрініс + жұмсақ ауысу + жазу + дыбыс
import sys,os,subprocess,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
W,P,L,OUT=sys.argv[1:5];X=sys.argv[5:] # қосымша: тек осы кадрларды сурет қылып шығару
CUT=[75,135,189,249,321,390,444,510]
T=[((-9,-9),2.3),((2.62,2.9),4.32),((5.04,),6.13),((6.78,),8.13),((8.52,8.9),10.52),((10.84,11.2),12.82),((13.1,13.62),14.62),((14.94,16.26),16.84),((17.4,17.6),99)]
im={}
for i,(a,_) in enumerate(T):
  for j in range(len(a)):
    q=np.asarray(Image.open(f'{L}/{i}_{j}.png').convert('RGBA')).astype(np.float32);r=np.where(q[...,3].max(1)>0)[0];y0,y1=r[0],r[-1]+1
    al=q[y0:y1,:,3:]/255;im[i,j]=(y0,q[y0:y1,:,:3]*al,al)
e=lambda x:(lambda v:v*v*(3-2*v))(min(1,max(0,x)))
def frame(f):
  a=np.asarray(Image.open(f'{W}/{f:03d}.jpg')).astype(np.float32)
  for c in CUT:
    if c<=f<c+8:
      k=e((f-c+1)/9);a=a*k+np.asarray(Image.open(f'{P}/{f:03d}.jpg')).astype(np.float32)*(1-k)
  a=a.copy();t=f/30
  for i,(at,en) in enumerate(T):
    for j,s in enumerate(at):
      if t<s or t>=en:continue
      k=e((t-s)/.27)*e((en-t)/.2);dy=round(22*(1-e((t-s)/.33)));y,c,al=im[i,j];y+=dy;h=len(c)
      a[y:y+h]=a[y:y+h]*(1-al*k)+c*k
  return np.clip(a+.5,0,255).astype(np.uint8)
if X:
  os.makedirs(OUT,exist_ok=True)
  for f in map(int,X):Image.fromarray(frame(f)).save(f'{OUT}/{f:03d}.jpg',quality=93)
  sys.exit()
p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i','public/mix.wav','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','19','-maxrate','15M','-bufsize','30M','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-t','21','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
with ThreadPoolExecutor(3) as ex:
  for b in range(0,630,12):
    for fr in ex.map(frame,range(b,min(630,b+12))):p.stdin.write(fr.tobytes())
p.stdin.close();sys.exit(p.wait())
