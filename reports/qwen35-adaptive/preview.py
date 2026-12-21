import pymupdf as pdf
from PIL import Image
doc=pdf.open('report.pdf')
out=Image.new('RGB',(3*362,2*510),'#999999')
for i,page in enumerate(doc):
 pix=page.get_pixmap(matrix=pdf.Matrix(.6,.6))
 out.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),(362*(i%3),510*(i//3)))
 print(i+1,page.get_text()[-160:].replace('\n',' '))
out.save('/var/tmp/dfm-adaptive-check.png')
