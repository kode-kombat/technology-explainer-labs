#!/usr/bin/env python3
"""Original controlled JPEG/PNG experiment plus separate 8x8 teaching model.

Requires Pillow; no downloaded photos, network, account, external font or API.
All source fixtures are generated here. The model is NOT a JPEG encoder or a
capture of the real encoder's intermediate coefficients. It uses a deliberately
uniform quantization step, not a JPEG standard/quality-derived quantization table.
"""
from pathlib import Path
from io import BytesIO
import hashlib
import json
import math
import platform
import random
import PIL
from PIL import Image, ImageDraw, JpegImagePlugin, features

BASE=Path(__file__).resolve().parent
SIZE=(256,160)
GLYPHS={
 'P':['11110','10001','10001','11110','10000','10000','10000'],
 'I':['11111','00100','00100','00100','00100','00100','11111'],
 'X':['10001','10001','01010','00100','01010','10001','10001'],
 'E':['11111','10000','10000','11110','10000','10000','11111'],
 'L':['10000','10000','10000','10000','10000','10000','11111']}


def grayscale_fixture():
 im=Image.new('L',SIZE,245);d=ImageDraw.Draw(im)
 for index,char in enumerate('PIXEL'):
  for y,row in enumerate(GLYPHS[char]):
   for x,on in enumerate(row):
    if on=='1':
     xx,yy=13+index*24+x*4,13+y*4
     d.rectangle((xx,yy,xx+3,yy+3),fill=22)
 d.rectangle((151,13,246,66),fill=42)
 d.line((147,71,247,19),fill=8,width=1)
 for y in range(85,160):
  for x in range(256):im.putpixel((x,y),(x+3*y)%256)
 return im


def color_fixture():
 # Colors have equal rounded Y in Pillow's actual YCbCr conversion.
 colors=[(255,0,0),(0,80,255)]
 assert [Image.new('RGB',(1,1),c).convert('YCbCr').getpixel((0,0))[0] for c in colors]==[76,76]
 im=Image.new('RGB',SIZE)
 for y in range(160):
  for x in range(256):im.putpixel((x,y),colors[x%2])
 return im


def texture_fixture():
 # Deterministic artificial continuous-tone/noisy texture, NOT a photograph.
 rng=random.Random(20261213);im=Image.new('RGB',SIZE)
 for y in range(160):
  for x in range(256):
   base=110+45*math.sin(x/17)+32*math.cos(y/13)
   noise=rng.randrange(-18,19)
   im.putpixel((x,y),tuple(max(0,min(255,round(base+noise+offset))) for offset in [18,0,-18]))
 return im


def metrics(source,decoded):
 assert source.size==decoded.size and source.mode==decoded.mode
 a=list(source.get_flattened_data());b=list(decoded.get_flattened_data());channels=1 if source.mode=='L' else 3
 flat_a=[v for pixel in a for v in ((pixel,) if channels==1 else pixel)]
 flat_b=[v for pixel in b for v in ((pixel,) if channels==1 else pixel)]
 delta=[x-y for x,y in zip(flat_a,flat_b)]
 return {'size':list(source.size),'mode':source.mode,
         'changed_pixels':sum(x!=y for x,y in zip(a,b)),
         'mean_absolute_channel_error':sum(abs(v) for v in delta)/len(delta),
         'max_absolute_channel_error':max(abs(v) for v in delta),
         'mse_channels':sum(v*v for v in delta)/len(delta)}


def encode(out,name,source,fmt,**options):
 target=out/name;source.save(target,format=fmt,**options)
 with Image.open(target) as opened:
  opened.load();decoded=opened.convert(source.mode)
  extra={}
  if fmt=='JPEG':
   extra={'sampling_code':JpegImagePlugin.get_sampling(opened),
          'quantization_tables':{str(k):v for k,v in opened.quantization.items()}}
 decoded.save(out/(target.stem+'-decoded.png'))
 return {'filename':name,'bytes':target.stat().st_size,'options':options,
         'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
         'decoded_pixel_sha256':hashlib.sha256(decoded.tobytes()).hexdigest(),
         **metrics(source,decoded),**extra},decoded


def dct(block):
 return [[.25*(1/math.sqrt(2) if u==0 else 1)*(1/math.sqrt(2) if v==0 else 1)*
          sum((block[y][x]-128)*math.cos((2*x+1)*u*math.pi/16)*math.cos((2*y+1)*v*math.pi/16)
              for y in range(8) for x in range(8)) for u in range(8)] for v in range(8)]


def idct(coeff):
 return [[128+.25*sum((1/math.sqrt(2) if u==0 else 1)*(1/math.sqrt(2) if v==0 else 1)*coeff[v][u]*
          math.cos((2*x+1)*u*math.pi/16)*math.cos((2*y+1)*v*math.pi/16)
          for v in range(8) for u in range(8)) for x in range(8)] for y in range(8)]


def teaching_model(out):
 block=[[40 if x<3 else 210 for x in range(8)] for y in range(8)]
 coeff=dct(block);inverse=idct(coeff)
 ideal_error=max(abs(block[y][x]-inverse[y][x]) for y in range(8) for x in range(8))
 assert ideal_error<1e-9
 step=40
 quant=[[round(v/step) for v in row] for row in coeff]
 dequant=[[v*step for v in row] for row in quant]
 reconstructed=idct(dequant)
 integer=[[max(0,min(255,round(v))) for v in row] for row in reconstructed]
 mse=sum((block[y][x]-integer[y][x])**2 for y in range(8) for x in range(8))/64
 assert mse>0 and any(v==0 for row in quant for v in row)
 inverse_integer=[[max(0,min(255,round(v))) for v in row] for row in inverse]
 assert inverse_integer==block
 for name,data in [('model-source.png',block),('model-noquant-inverse.png',inverse_integer),('model-reconstructed.png',integer)]:
  im=Image.new('L',(8,8));im.putdata([v for row in data for v in row]);im.save(out/name)
 return {'label':'SEPARATE AUTHORED 8x8 MODEL — NOT REAL JPEG ENCODER INTERNALS',
         'source':block,'dct_coefficients_rounded_3dp':[[round(v,3) for v in row] for row in coeff],
         'ideal_transform_inverse_max_error':ideal_error,'uniform_step':step,
         'quantized_coefficients':quant,'zero_quantized_coefficients':sum(v==0 for row in quant for v in row),
         'reconstructed_integer_pixels':integer,'mse':mse,
         'scalar_rounding_example':{'inputs':[10,19],'step':40,'quantized':[round(10/40),round(19/40)],'restored':[0,0]},
         'limits':['Uniform step40 and Python round are authored choices, not real JPEG table/rounding claims.',
                   'Floating transform roundtrip control is near exact; quantization loses information.',
                   'No bitstream, entropy coding, chroma transform/subsampling or complete JPEG decoder modeled.']}


def main():
 out=BASE/'output';out.mkdir(exist_ok=True)
 gray=grayscale_fixture();color=color_fixture();texture=texture_fixture()
 for name,im in [('gray-source.png',gray),('color-source.png',color),('texture-source.png',texture)]:im.save(out/name)
 records=[]
 def case(name,source,fmt,**options):
  record,decoded=encode(out,name,source,fmt,**options);records.append(record);return record,decoded
 gray_png,_=case('gray-lossless.png',gray,'PNG')
 gray_low,gray_low_pixels=case('gray-q20.jpg',gray,'JPEG',quality=20)
 gray_high,_=case('gray-q100.jpg',gray,'JPEG',quality=100)
 color_full,_=case('color-q95-444.jpg',color,'JPEG',quality=95,subsampling=0)
 color_sub,_=case('color-q95-420.jpg',color,'JPEG',quality=95,subsampling=2)
 texture_png,_=case('texture-lossless.png',texture,'PNG')
 texture_jpeg,_=case('texture-q50.jpg',texture,'JPEG',quality=50,subsampling=0)
 assert gray_png['changed_pixels']==0
 assert gray_low['changed_pixels']>0 and gray_high['changed_pixels']>0
 assert color_full['quantization_tables']==color_sub['quantization_tables']
 assert color_full['sampling_code']==0 and color_sub['sampling_code']==2
 assert color_sub['mean_absolute_channel_error']>color_full['mean_absolute_channel_error']
 assert texture_jpeg['bytes']<texture_png['bytes'] and texture_jpeg['changed_pixels']>0
 converted_png,converted_pixels=case('jpeg-decoded-then-png.png',gray_low_pixels,'PNG')
 conversion_vs_original=metrics(gray,converted_pixels)
 assert converted_png['changed_pixels']==0
 assert conversion_vs_original['changed_pixels']==gray_low['changed_pixels']
 # Resampling is a separate operation, done before lossless PNG storage.
 resized=gray.resize((128,80),Image.Resampling.BILINEAR).resize(SIZE,Image.Resampling.BILINEAR)
 resized_record,resized_decoded=case('resampled-then-png.png',resized,'PNG')
 resampling_vs_original=metrics(gray,resized_decoded)
 assert resized_record['changed_pixels']==0 and resampling_vs_original['changed_pixels']>0
 result={'checks_passed':True,'versions':{'python':platform.python_version(),'pillow':PIL.__version__,
         'jpeg_codec':features.version('jpg'),'libjpeg_turbo':features.check_feature('libjpeg_turbo'),
         'libjpeg_turbo_version':features.version_feature('libjpeg_turbo')},
         'fixtures':'Original generated grayscale text/edge, equal-rounded-Y color stripes, synthetic texture; no external photos/fonts.',
         'encoded_cases':records,'resampling_vs_original':resampling_vs_original,
         'jpeg_to_png_vs_original':conversion_vs_original,
         'model':teaching_model(out),
         'limits':['JPEG cases encode original256x160 pixels directly; no encode-time resizing. Display crops/enlargements are separately labelled.',
                   'Grayscale quantization control has no color subsampling; quality100 observed non-lossless in this fixture.',
                   'Color sampling comparison holds quality95 and quantization tables equal; not every encoder has the same quality mapping.',
                   'File sizes/quality errors apply only to these fixtures and actual codec; no universal format ranking.',
                   'Model is separate, not actual codec coefficients or a complete JPEG encoder.'],
         'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 (BASE/'proof-results.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'versions':result['versions'],'cases':[{k:r[k] for k in ['filename','bytes','changed_pixels','mean_absolute_channel_error']} for r in records],
       'model_mse':result['model']['mse'],'model_zero_coefficients':result['model']['zero_quantized_coefficients']},indent=2))

if __name__=='__main__':main()
