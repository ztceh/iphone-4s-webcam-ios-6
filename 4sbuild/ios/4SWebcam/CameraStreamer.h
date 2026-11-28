#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>

@interface CameraStreamer : NSObject <AVCaptureVideoDataOutputSampleBufferDelegate>

@property(nonatomic, readonly, getter=isRunning) BOOL running;

@property(nonatomic) BOOL frontCamera;
@property(nonatomic) NSInteger resolution;
@property(nonatomic) NSInteger fps;
@property(nonatomic) float jpegQuality;
@property(nonatomic) NSInteger port;

- (BOOL)start:(NSError **)error;
- (void)stop;

@end
