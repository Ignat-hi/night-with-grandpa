import os
b1=r"E:\GNight\Audio\Generated"
b2=r"E:\GNight\Audio\Generated\SFX_Batch2"
m=r"E:\GNight\Audio\Music\PCM16"
for nm,p in (("Generated",b1),("SFX_Batch2",b2),("Music\\PCM16",m)):
    if not os.path.isdir(p):
        print(nm,"DIR MISSING"); continue
    wavs=[f for f in os.listdir(p) if f.lower().endswith(".wav")]
    print("%-14s dir OK, %d wav files" % (nm,len(wavs)))
