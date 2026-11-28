#import "CameraStreamer.h"
#import <ImageIO/ImageIO.h>
#import <sys/socket.h>
#import <netinet/in.h>
#import <unistd.h>
#import <pthread.h>
#import <errno.h>
#import <stdint.h>
#import <CoreImage/CoreImage.h>

@interface CameraStreamer () {
    int _listenFD, _clientFD;
    BOOL _running;
    pthread_mutex_t _lock;
    AVCaptureSession *_session;
    AVCaptureVideoDataOutput *_output;
    CIContext *_ciContext;
}
- (void)acceptLoop;
@end

// Send all bytes without allowing a disconnected Linux receiver to SIGPIPE-kill the app.
static BOOL writeAll(int fd, const void *buffer, size_t length) {
    const uint8_t *p = (const uint8_t *)buffer;
    size_t done = 0;
    while (done < length) {
        ssize_t n = send(fd, p + done, length - done, 0);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return NO;
        done += (size_t)n;
    }
    return YES;
}

@implementation CameraStreamer

- (id)init {
    if ((self = [super init])) {
        _listenFD = -1;
        _clientFD = -1;
        _frontCamera = NO;
        _resolution = 480;
        _fps = 15;
        _jpegQuality = 0.5f;
        _port = 4747;
        pthread_mutex_init(&_lock, NULL);
        _ciContext = [CIContext contextWithOptions:nil];
    }
    return self;
}

- (BOOL)isRunning { return _running; }

- (BOOL)start:(NSError **)error {
    if (_running) return YES;

    AVCaptureDevice *cam = nil;
    NSArray *cameras = [AVCaptureDevice devicesWithMediaType:AVMediaTypeVideo];

    AVCaptureDevicePosition wantedPosition = self.frontCamera
        ? AVCaptureDevicePositionFront
        : AVCaptureDevicePositionBack;

    for (AVCaptureDevice *device in cameras) {
        if (device.position == wantedPosition) {
            cam = device;
            break;
        }
    }

    // Fallback jika kamera yang dipilih tidak tersedia.
    if (!cam) {
        cam = [AVCaptureDevice defaultDeviceWithMediaType:AVMediaTypeVideo];
    }

    if (!cam) {
        if (error) *error = [NSError errorWithDomain:@"4SWebcam" code:1 userInfo:@{NSLocalizedDescriptionKey:@"No camera device"}];
        return NO;
    }

    NSError *e = nil;
    AVCaptureDeviceInput *input = [AVCaptureDeviceInput deviceInputWithDevice:cam error:&e];
    if (!input) {
        if (error) *error = e;
        return NO;
    }

    if (self.port < 1024 || self.port > 65535) {
        if (error) *error = [NSError errorWithDomain:@"4SWebcam"
            code:4
            userInfo:@{NSLocalizedDescriptionKey:@"Port must be between 1024 and 65535"}];
        return NO;
    }

    _listenFD = socket(AF_INET, SOCK_STREAM, 0);
    if (_listenFD < 0) {
        if (error) *error = [NSError errorWithDomain:@"4SWebcam" code:2 userInfo:@{NSLocalizedDescriptionKey:@"Cannot create TCP socket"}];
        return NO;
    }

    int yes = 1;
    setsockopt(_listenFD, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof(yes));
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_len = sizeof(addr);
    addr.sin_family = AF_INET;
    addr.sin_port = htons((uint16_t)self.port);
    addr.sin_addr.s_addr = htonl(INADDR_ANY);

    if (bind(_listenFD, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(_listenFD, 1) < 0) {
        close(_listenFD);
        _listenFD = -1;
        if (error) *error = [NSError errorWithDomain:@"4SWebcam" code:3 userInfo:@{NSLocalizedDescriptionKey:@"Cannot listen on TCP port 4747"}];
        return NO;
    }

    _session = [[AVCaptureSession alloc] init];

    if (self.resolution >= 720 &&
        [_session canSetSessionPreset:AVCaptureSessionPreset1280x720]) {
        _session.sessionPreset = AVCaptureSessionPreset1280x720;
    } else if ([_session canSetSessionPreset:AVCaptureSessionPreset640x480]) {
        _session.sessionPreset = AVCaptureSessionPreset640x480;
    } else {
        _session.sessionPreset = AVCaptureSessionPresetLow;
    }
    if ([_session canAddInput:input]) [_session addInput:input];

    _output = [[AVCaptureVideoDataOutput alloc] init];
    _output.videoSettings = @{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_32BGRA)};
    _output.alwaysDiscardsLateVideoFrames = YES;
    dispatch_queue_t queue = dispatch_queue_create("webcam.capture", DISPATCH_QUEUE_SERIAL);
    [_output setSampleBufferDelegate:self queue:queue];
    if ([_session canAddOutput:_output]) [_session addOutput:_output];

    // Apply FPS using the iOS 6-compatible AVCaptureConnection API.
    NSInteger selectedFPS = self.fps;
    if (selectedFPS != 15 && selectedFPS != 24 && selectedFPS != 30) {
        selectedFPS = 15;
    }

    AVCaptureConnection *connection =
        [_output connectionWithMediaType:AVMediaTypeVideo];

    if (connection && [connection isVideoMinFrameDurationSupported]) {
        connection.videoMinFrameDuration = CMTimeMake(1, (int32_t)selectedFPS);
    }

    _running = YES;
    dispatch_async(dispatch_get_global_queue(DISPATCH_QUEUE_PRIORITY_DEFAULT, 0), ^{ [self acceptLoop]; });
    [_session startRunning];
    return YES;
}

- (void)acceptLoop {
    while (_running) {
        int fd = accept(_listenFD, NULL, NULL);
        if (fd < 0) {
            if (!_running) break;
            if (errno == EINTR) continue;
            usleep(100000);
            continue;
        }

        // iOS uses SO_NOSIGPIPE per socket; without it send() can terminate the app
        // when the Linux receiver closes its connection.
        int noSigPipe = 1;
        setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &noSigPipe, sizeof(noSigPipe));

        pthread_mutex_lock(&_lock);
        if (_clientFD >= 0) {
            shutdown(_clientFD, SHUT_RDWR);
            close(_clientFD);
        }
        _clientFD = fd;
        pthread_mutex_unlock(&_lock);
    }
}

- (void)captureOutput:(AVCaptureOutput *)output didOutputSampleBuffer:(CMSampleBufferRef)sampleBuffer fromConnection:(AVCaptureConnection *)connection {
    if (!_running) return;
    CVImageBufferRef pixel = CMSampleBufferGetImageBuffer(sampleBuffer);
    if (!pixel) return;

    CIImage *ci = [CIImage imageWithCVPixelBuffer:pixel];
    if (!_ciContext) return;
    CGImageRef cg = [_ciContext createCGImage:ci fromRect:ci.extent];
    if (!cg) return;

    NSMutableData *jpeg = [NSMutableData data];
    CGImageDestinationRef dest = CGImageDestinationCreateWithData((__bridge CFMutableDataRef)jpeg, CFSTR("public.jpeg"), 1, NULL);
    if (dest) {
        float quality = self.jpegQuality;
        if (quality < 0.1f) quality = 0.1f;
        if (quality > 1.0f) quality = 1.0f;
        NSDictionary *opts = @{(id)kCGImageDestinationLossyCompressionQuality:@(quality)};
        CGImageDestinationAddImage(dest, cg, (__bridge CFDictionaryRef)opts);
        CGImageDestinationFinalize(dest);
        CFRelease(dest);
    }
    CGImageRelease(cg);
    if (jpeg.length == 0 || jpeg.length > 8 * 1024 * 1024) return;

    uint32_t frameLength = htonl((uint32_t)jpeg.length);
    pthread_mutex_lock(&_lock);
    if (_clientFD >= 0) {
        if (!writeAll(_clientFD, &frameLength, sizeof(frameLength)) || !writeAll(_clientFD, jpeg.bytes, jpeg.length)) {
            shutdown(_clientFD, SHUT_RDWR);
            close(_clientFD);
            _clientFD = -1;
        }
    }
    pthread_mutex_unlock(&_lock);
}

- (void)stop {
    if (!_running && _listenFD < 0 && _clientFD < 0) return;
    _running = NO;
    if (_session) [_session stopRunning];

    if (_listenFD >= 0) {
        shutdown(_listenFD, SHUT_RDWR);
        close(_listenFD);
        _listenFD = -1;
    }
    pthread_mutex_lock(&_lock);
    if (_clientFD >= 0) {
        shutdown(_clientFD, SHUT_RDWR);
        close(_clientFD);
        _clientFD = -1;
    }
    pthread_mutex_unlock(&_lock);
    _output = nil;
    _session = nil;
}

- (void)dealloc {
    [self stop];
    pthread_mutex_destroy(&_lock);
}
@end
