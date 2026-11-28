# 4S Webcam Hybrid — source prototype

Target: iPhone 4S / iOS 6.1.3 / ARMv7 + Linux Mint XFCE.

This archive contains actual source files (not only this README): an Objective-C iOS camera streamer, a Python Linux receiver, Theos packaging metadata, and helper scripts.

## Transport design
- The iPhone app listens on TCP port 4747 and sends frames as 4-byte big-endian length + JPEG bytes.
- USB: `iproxy 4747 4747 <UDID>` forwards the iPhone port through usbmuxd.
- Wi-Fi: the receiver connects directly to the iPhone's LAN IP.
- Auto mode tries USB first and falls back to Wi-Fi; it rechecks USB after a disconnect/session restart.

## Linux setup
```bash
sudo apt update
sudo apt install python3 ffmpeg v4l2loopback-dkms v4l-utils usbmuxd libimobiledevice-utils libusbmuxd-tools
sudo modprobe v4l2loopback video_nr=10 card_label="iPhone 4S Webcam" exclusive_caps=1
idevice_id -l
iproxy 4747 4747 YOUR_UDID
```
Open the iPhone app, tap Start, then on Linux:
```bash
python3 linux/receiver.py --mode auto --host IPHONE_WIFI_IP --device /dev/video10
```
USB-only: `--mode usb`. Wi-Fi-only: `--mode wifi --host IP`.

## Build
Requires Theos and a compatible iOS SDK. From `ios/4SWebcam`, run `make package`.

## Honest status / limitations
This is source code, not a prebuilt IPA or DEB. It has not been compiled or tested on physical iOS 6.1.3 hardware. The USB path is usbmuxd port forwarding via iproxy, not native USB Video Class. Keep the app in the foreground; auto-launch on cable insertion and background streaming are not implemented. First hardware test may require compatibility fixes for the exact Theos/SDK toolchain.
