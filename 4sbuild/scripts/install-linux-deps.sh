#!/bin/sh
set -eu
sudo apt update
sudo apt install -y python3 ffmpeg v4l2loopback-dkms v4l-utils usbmuxd libimobiledevice-utils libusbmuxd-tools
