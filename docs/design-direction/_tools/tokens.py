import json
def lum(h):
    h=h.lstrip('#'); r,g,b=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    f=lambda c:c/12.92 if c<=0.03928 else ((c+0.055)/1.055)**2.4
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
def cr(a,b):
    x,y=sorted([lum(a),lum(b)],reverse=True); return (x+0.05)/(y+0.05)
T={
'A-light':dict(bg='#F5F5F7',surface='#FFFFFF',sidebar='#ECECF0',text='#1D1D1F',muted='#5E5E66',accent='#0062CC',onaccent='#FFFFFF',safe='#1B7A3A',caution='#8F5200',danger='#BF2118',
  safebg='#E3F4E8',cautionbg='#FBEFD9',dangerbg='#FBE5E3',console='#FFFFFF',consoletext='#1D1D1F'),
'A-dark':dict(bg='#1C1C1E',surface='#2C2C2E',sidebar='#242426',text='#F5F5F7',muted='#A3A3AB',accent='#5AAEFF',onaccent='#00203F',safe='#4CD27A',caution='#F2B24A',danger='#FF7B72',
  safebg='#1F3A2A',cautionbg='#43351A',dangerbg='#4A2422',console='#161618',consoletext='#F5F5F7'),
'B-light':dict(bg='#F3F3F3',surface='#FFFFFF',sidebar='#EBEBEB',text='#1A1A1A',muted='#5A5A5A',accent='#0F6CBD',onaccent='#FFFFFF',safe='#0E700E',caution='#835B00',danger='#B10E1C',
  safebg='#DFF6DD',cautionbg='#FFF4CE',dangerbg='#FDE7E9',console='#FFFFFF',consoletext='#1A1A1A'),
'B-dark':dict(bg='#202020',surface='#2B2B2B',sidebar='#1B1B1B',text='#FFFFFF',muted='#C2C2C2',accent='#479EF5',onaccent='#001B33',safe='#6CCB5F',caution='#FCE100',danger='#FF99A4',
  safebg='#1E3A1B',cautionbg='#433519',dangerbg='#4A1F26',console='#171717',consoletext='#F2F2F2'),
'C-dark':dict(bg='#0B0D10',surface='#12151A',sidebar='#0E1115',text='#E7EAEE',muted='#8E98A5',accent='#8B95FF',onaccent='#0B0D10',safe='#3DD68C',caution='#F5A524',danger='#FF6B70',
  safebg='#11302A',cautionbg='#3A2A0E',dangerbg='#3F1A1D',console='#080A0D',consoletext='#D5DAE0'),
'C-light':dict(bg='#F6F7F9',surface='#FFFFFF',sidebar='#EEF0F3',text='#111418',muted='#586270',accent='#4450CC',onaccent='#FFFFFF',safe='#0F7A4A',caution='#8A5300',danger='#C42A30',
  safebg='#DDF4E9',cautionbg='#FBEBD0',dangerbg='#FBE3E4',console='#FFFFFF',consoletext='#111418'),
}
if __name__=='__main__':
    for k,t in T.items():
        pairs=[('text','bg'),('text','surface'),('muted','bg'),('muted','surface'),('muted','sidebar'),('accent','bg'),('accent','surface'),('onaccent','accent'),
               ('safe','safebg'),('caution','cautionbg'),('danger','dangerbg'),('safe','surface'),('caution','surface'),('danger','surface'),('consoletext','console')]
        print(k)
        for a,b in pairs:
            r=cr(t[a],t[b]); print(f"  {a:11s}{b:10s}{r:5.2f} {'OK' if r>=4.5 else 'FAIL'}")
