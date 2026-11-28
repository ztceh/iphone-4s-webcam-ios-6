ARCHS = armv7
TARGET = iphone:clang:9.2:6.0

include $(THEOS)/makefiles/common.mk

APPLICATION_NAME = 4SWebcam

4SWebcam_FILES = main.m AppDelegate.m ViewController.m CameraStreamer.m
4SWebcam_FRAMEWORKS = UIKit AVFoundation CoreMedia CoreVideo CoreImage ImageIO QuartzCore
4SWebcam_RESOURCE_FILES = Info.plist Icon.png Icon@2x.png
4SWebcam_CFLAGS = -fobjc-arc

include $(THEOS_MAKE_PATH)/application.mk
