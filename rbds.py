import numpy as np
import gnuradio.gr as gr
import pmt

def crc(data,poly,n):
    k = poly.bit_length()
    
    syndrome = data
    for i in range(n-1,k-2,-1):
        if ((syndrome>>i)&1): #if leading 1, can divide
            syndrome ^= (poly<<(i+1-k))
    return syndrome
    
def pic2cs(pic):
    cs = [None]*4
    r = pic
    if (r >= 21672 and r < 39247):
        cs[0] = 'W'
        r -= 21672
    elif (r >= 4096 and r < 21672):
        cs[0] = 'K'
        r -= 4096
    else:
        return "invalid call sign"
    cs[1] = chr(r//676+65)
    r -= r//676 * 676
    cs[2] = chr(r//26+65)
    r -= r//26 * 26
    cs[3] = chr(r+65)
    return ''.join(cs)

class blk(gr.sync_block):
    def __init__(self):
        gr.sync_block.__init__(
            self,
            name='RDS Decoder',
            in_sig=[np.byte],
            out_sig=None
        )
        self.set_output_multiple(104*100)
        self.message_port_register_out(pmt.intern('station'))
        self.message_port_register_out(pmt.intern('radiotext'))
        
    def work(self, input_items, output_items):
        bits = [int(a) for a in input_items[0]]
	    
        #GRP_MASK = (1 << 104) - 1
	    
        reg = 0
        bit_counter = 0
        radiotext = [""]*64
        ps = [""]*8
        for bit in bits:
            bit_counter += 1
            reg = ((reg << 1) | bit)

            block_d = reg & 0x3FFFFFF
            block_c = (reg >> 26) & 0x3FFFFFF
            block_b = (reg >> 52) & 0x3FFFFFF
            block_a = (reg >> 78) & 0x3FFFFFF

            if (crc(block_a, 0x5B9, 26) == 0x0fc and
                crc(block_b, 0x5B9, 26) == 0x198 and
                crc(block_c, 0x5B9, 26) == 0x168 and
                crc(block_d, 0x5B9, 26) == 0x1b4):
                #print(f"FULL GROUP SYNC at bit {bit_counter}")
                
                block_a = (block_a >> 10) & 0xFFFF
                block_b = (block_b >> 10) & 0xFFFF
                block_c = (block_c >> 10) & 0xFFFF
                block_d = (block_d >> 10) & 0xFFFF
                
                #print("PI: " + hex(block_a))
                
                gtype = block_b >> 12
                #print(f"GTYPE: {gtype}")
                match gtype:
                    case 0:
                        segment = block_b & 0x3
                        ps[segment*2] = chr(block_d >> 8)
                        ps[segment*2+1] = chr(block_d & 0xFF)
                        if segment == 3:
                            self.message_port_pub(pmt.intern('station'), pmt.intern(''.join(ps)))
                            #print(''.join(ps))
                    case 2:
                        segment = block_b & 0xF
                        #print(f"Segment {segment}")
                        radiotext[segment*4] = chr(block_c >> 8)
                        radiotext[segment*4+1] = chr(block_c & 0xFF)
                        radiotext[segment*4+2] = chr(block_d >> 8)
                        radiotext[segment*4+3] = chr(block_d & 0xFF)
                        #ab = (block_b >> 11) & 1
                        #print(f"A/B: {ab}")
                    
                full_radiotext = ''.join(radiotext)
                if '\r' in full_radiotext:
                    self.message_port_pub(pmt.intern('radiotext'), pmt.intern(full_radiotext))
                    radiotext = [""]*64

        return len(input_items[0])
