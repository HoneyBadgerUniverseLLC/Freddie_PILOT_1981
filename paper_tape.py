"""Checksummed KIM monitor ASCII paper tape; sparse load addresses allowed."""
def tape(image):
    keys=sorted(image);lines=[];i=0
    while i<len(keys):
        start=keys[i];b=[]
        while i<len(keys) and keys[i]==start+len(b) and len(b)<24:
            b.append(image[keys[i]]);i+=1
        fields=bytes([len(b),start>>8,start&255,*b])
        lines.append(';'+fields.hex().upper()+f'{sum(fields)&65535:04X}')
    end=bytes([0,len(lines)>>8,len(lines)&255])
    lines.append(';'+end.hex().upper()+f'{sum(end)&65535:04X}')
    return ('\r\n'.join(lines)+'\r\n').encode()

def decode(data):
    result={}; records=0; ended=False
    for line in data.decode('ascii').splitlines():
        if ended or not line.startswith(';'):raise ValueError("Invalid paper-tape record")
        raw=bytes.fromhex(line[1:])
        if len(raw)<5 or sum(raw[:-2])&65535!=int.from_bytes(raw[-2:],'big'):
            raise ValueError("Invalid paper-tape checksum")
        size,addr=raw[0],int.from_bytes(raw[1:3],'big')
        if len(raw)!=5+size:raise ValueError("Wrong record length")
        if size==0:
            if addr!=records:raise ValueError("Wrong end record count")
            ended=True
        else:
            for i,v in enumerate(raw[3:-2]):
                if addr+i in result:raise ValueError("Overlapping paper-tape records")
                result[addr+i]=v
            records+=1
    if not ended:raise ValueError("Missing paper-tape end record")
    return result
