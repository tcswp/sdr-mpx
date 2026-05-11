# FM MPX and RBDS/RDS Decoder

An SDR pipeline implementing FM stereo demodulation and Radio Broadcast Data System decoding in GNU Radio and Python.

## Overview/Motivation

While I was driving and listening to the radio recently, glancing over at the artist and track name displayed on the head unit, I began to wonder how exactly that information is transmitted with the audio signal. This project is my attempt at decoding these RBDS signals. I've also implemented a stereo receiver along with it.

## Implementation Notes

The FM multiplex is downconverted to baseband, low-pass filtered to isolate the channel, then demodulated with a polar discriminator. The channel consists of the mono audio signal, a pilot signal, the DSB-SC stereo signal, the BPSK RDBS signal, and an SCA signal (out of scope for this project). Both the stereo and RDBS depend on harmonics of the pilot for coherent demodulation. I put a tight filter on the 19 kHz pilot signal and track it with a PLL. This allows recovery of the 38 kHz stereo carrier and the 57 kHz RDBS carrier by squaring and cubing the PLL output, respectively. After mixing the stereo down to baseband, it is then matrixed with the mono signal and deemphasized to give the stereo output.

The 57 kHz carrier is likewise mixed to baseband and then matched filtered with a root raised cosine filter to restore the pulse shape. The pulses are fed into a symbol synchronizer followed by a Costas loop for symbol and phase synchronization. At this point the pulses are ready for decoding. RDBS is a differential Manchester encoded signal. The NRZ is differentially encoded and then Manchester encoded before modulating the carrier. Since a carrier modulated with a bipolar square wave thats phase changes represent data is the same thing as a BPSK signal, the output of the 2nd order Costas loop gives us the differentially encoded sequence. The differentially decoded sequence is finally fed to Python which decodes the RDBS data.

Error detection as well as data synchronization is achieved via 10-bit CRCs. With known CRC polynomial and offset words, we can determine whether we have found a block of data. I implemented a shift register and search for a sequence of CRC matches to determine whether I am synchronized to the data. Once synced, the Python block feeds the PS and RadioText back to the flowgraph to display the information to the user.

![alt text](flowgraph.png)

## Usage

To make the Python block amenable to version control without the complexity of an OOT module, I've created a wrapper function in the flowgraph embedded Python block that calls the RDBS decoder module. For some reason, the module can't be found when you run GRC from a desktop shortcut, but works perfectly fine when run in the shell as long as the module is in the same directory:
```
gnuradio-companion ./sdr-mpx.grc
```