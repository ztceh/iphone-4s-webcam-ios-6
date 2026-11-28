
#import "ViewController.h"
#import "CameraStreamer.h"

@interface ViewController () <UITextFieldDelegate>

@property(nonatomic,strong) UILabel *status;
@property(nonatomic,strong) UILabel *qualityLabel;
@property(nonatomic,strong) UIButton *toggle;
@property(nonatomic,strong) CameraStreamer *streamer;

@property(nonatomic,strong) UISegmentedControl *cameraControl;
@property(nonatomic,strong) UISegmentedControl *resolutionControl;
@property(nonatomic,strong) UISegmentedControl *fpsControl;
@property(nonatomic,strong) UISlider *qualitySlider;
@property(nonatomic,strong) UITextField *portField;
@property(nonatomic,strong) UIScrollView *settingsScroll;
@property(nonatomic,strong) UIView *streamView;
@property(nonatomic,strong) UILabel *streamStatus;

@end

@implementation ViewController

- (UILabel *)makeLabel:(NSString *)text frame:(CGRect)frame size:(CGFloat)size color:(UIColor *)color {
    UILabel *label = [[UILabel alloc] initWithFrame:frame];
    label.text = text;
    label.font = [UIFont systemFontOfSize:size];
    label.textColor = color;
    label.backgroundColor = [UIColor clearColor];
    return label;
}

- (UISegmentedControl *)makeSegment:(NSArray *)items frame:(CGRect)frame {
    UISegmentedControl *control = [[UISegmentedControl alloc] initWithItems:items];
    control.frame = frame;
    control.segmentedControlStyle = UISegmentedControlStyleBar;
    control.tintColor = [UIColor colorWithRed:0.12 green:0.48 blue:0.95 alpha:1];
    return control;
}

- (void)viewDidLoad {
    [super viewDidLoad];

    self.view.backgroundColor =
        [UIColor colorWithRed:0.055 green:0.065 blue:0.085 alpha:1];

    self.streamer = [[CameraStreamer alloc] init];

    self.settingsScroll = [[UIScrollView alloc] initWithFrame:self.view.bounds];
    UIScrollView *scroll = self.settingsScroll;
    scroll.autoresizingMask = UIViewAutoresizingFlexibleWidth |
                              UIViewAutoresizingFlexibleHeight;
    [self.view addSubview:scroll];

    UIColor *white = [UIColor whiteColor];
    UIColor *muted = [UIColor colorWithWhite:0.65 alpha:1];
    UIColor *blue = [UIColor colorWithRed:0.15 green:0.50 blue:1 alpha:1];

    // HEADER
    UIImageView *appIcon = [[UIImageView alloc] initWithImage:
        [UIImage imageNamed:@"Icon@2x.png"]];
    appIcon.frame = CGRectMake(20, 16, 48, 48);
    appIcon.contentMode = UIViewContentModeScaleAspectFit;
    [scroll addSubview:appIcon];

    UILabel *title = [self makeLabel:@"Webcam"
        frame:CGRectMake(78, 18, 220, 38)
        size:29 color:white];
    title.font = [UIFont boldSystemFontOfSize:29];
    [scroll addSubview:title];

    UILabel *subtitle = [self makeLabel:@"iPhone camera streaming"
        frame:CGRectMake(79, 55, 220, 22)
        size:12 color:muted];
    [scroll addSubview:subtitle];

    // STATUS PANEL
    UIView *statusPanel = [[UIView alloc] initWithFrame:CGRectMake(16, 92, 288, 65)];
    statusPanel.backgroundColor = [UIColor colorWithWhite:0.12 alpha:1];
    statusPanel.layer.cornerRadius = 9;
    [scroll addSubview:statusPanel];

    UILabel *statusTitle = [self makeLabel:@"CONNECTION STATUS"
        frame:CGRectMake(13, 8, 250, 18)
        size:10 color:muted];
    [statusPanel addSubview:statusTitle];

    self.status = [self makeLabel:@"● Stopped · TCP 4747"
        frame:CGRectMake(13, 29, 260, 25)
        size:14 color:white];
    self.status.font = [UIFont boldSystemFontOfSize:14];
    [statusPanel addSubview:self.status];

    // CAMERA
    [scroll addSubview:[self makeLabel:@"CAMERA"
        frame:CGRectMake(20, 174, 280, 20)
        size:11 color:muted]];

    self.cameraControl = [self makeSegment:@[@"Rear", @"Front"]
        frame:CGRectMake(20, 198, 280, 36)];
    self.cameraControl.selectedSegmentIndex = 0;
    [scroll addSubview:self.cameraControl];

    // RESOLUTION
    [scroll addSubview:[self makeLabel:@"RESOLUTION"
        frame:CGRectMake(20, 249, 280, 20)
        size:11 color:muted]];

    self.resolutionControl = [self makeSegment:@[@"480p", @"720p"]
        frame:CGRectMake(20, 273, 280, 36)];
    self.resolutionControl.selectedSegmentIndex = 0;
    [scroll addSubview:self.resolutionControl];

    // FPS
    [scroll addSubview:[self makeLabel:@"FRAME RATE"
        frame:CGRectMake(20, 324, 280, 20)
        size:11 color:muted]];

    self.fpsControl = [self makeSegment:@[@"15 FPS", @"24 FPS", @"30 FPS"]
        frame:CGRectMake(20, 348, 280, 36)];
    self.fpsControl.selectedSegmentIndex = 0;
    [scroll addSubview:self.fpsControl];

    // JPEG QUALITY
    [scroll addSubview:[self makeLabel:@"JPEG QUALITY"
        frame:CGRectMake(20, 399, 200, 20)
        size:11 color:muted]];

    self.qualityLabel = [self makeLabel:@"50%"
        frame:CGRectMake(245, 399, 55, 20)
        size:12 color:blue];
    self.qualityLabel.textAlignment = NSTextAlignmentRight;
    [scroll addSubview:self.qualityLabel];

    self.qualitySlider = [[UISlider alloc] initWithFrame:CGRectMake(18, 421, 284, 30)];
    self.qualitySlider.minimumValue = 0.1;
    self.qualitySlider.maximumValue = 1.0;
    self.qualitySlider.value = 0.5;
    self.qualitySlider.minimumTrackTintColor = blue;
    [self.qualitySlider addTarget:self
        action:@selector(qualityChanged:)
        forControlEvents:UIControlEventValueChanged];
    [scroll addSubview:self.qualitySlider];

    // TCP PORT
    [scroll addSubview:[self makeLabel:@"TCP PORT"
        frame:CGRectMake(20, 465, 280, 20)
        size:11 color:muted]];

    self.portField = [[UITextField alloc] initWithFrame:CGRectMake(20, 490, 280, 38)];
    self.portField.borderStyle = UITextBorderStyleRoundedRect;
    self.portField.backgroundColor = [UIColor whiteColor];
    self.portField.textColor = [UIColor blackColor];
    self.portField.font = [UIFont systemFontOfSize:15];
    self.portField.text = @"4747";
    self.portField.keyboardType = UIKeyboardTypeNumberPad;
    self.portField.delegate = self;
    [scroll addSubview:self.portField];

    // START / STOP
    self.toggle = [UIButton buttonWithType:UIButtonTypeCustom];
    self.toggle.frame = CGRectMake(20, 550, 280, 48);
    self.toggle.backgroundColor = blue;
    self.toggle.layer.cornerRadius = 9;
    [self.toggle setTitle:@"START WEBCAM" forState:UIControlStateNormal];
    [self.toggle setTitleColor:white forState:UIControlStateNormal];
    self.toggle.titleLabel.font = [UIFont boldSystemFontOfSize:15];
    [self.toggle addTarget:self
        action:@selector(toggleStream)
        forControlEvents:UIControlEventTouchUpInside];
    [scroll addSubview:self.toggle];

    UILabel *footer = [self makeLabel:@"Keep this app open while streaming."
        frame:CGRectMake(20, 610, 280, 25)
        size:11 color:muted];
    footer.textAlignment = NSTextAlignmentCenter;
    [scroll addSubview:footer];

    scroll.contentSize = CGSizeMake(320, 650);
}

- (void)showStreamingScreen {
    if (self.streamView) {
        [self.streamView removeFromSuperview];
    }

    UIView *screen = [[UIView alloc] initWithFrame:self.view.bounds];
    screen.autoresizingMask = UIViewAutoresizingFlexibleWidth |
                              UIViewAutoresizingFlexibleHeight;
    screen.backgroundColor = [UIColor blackColor];

    UILabel *status = [[UILabel alloc] initWithFrame:
        CGRectMake(15, 65, self.view.bounds.size.width - 30, 35)];
    status.autoresizingMask = UIViewAutoresizingFlexibleWidth;
    status.text = [NSString stringWithFormat:@"STREAMING · TCP %ld",
        (long)self.streamer.port];
    status.textColor = [UIColor colorWithWhite:0.75 alpha:1];
    status.backgroundColor = [UIColor clearColor];
    status.textAlignment = NSTextAlignmentCenter;
    status.font = [UIFont systemFontOfSize:13];
    [screen addSubview:status];

    UIButton *stopButton = [UIButton buttonWithType:UIButtonTypeCustom];
    stopButton.frame = CGRectMake(25,
        self.view.bounds.size.height - 85,
        self.view.bounds.size.width - 50, 48);
    stopButton.autoresizingMask = UIViewAutoresizingFlexibleWidth |
                                  UIViewAutoresizingFlexibleTopMargin;
    stopButton.backgroundColor = [UIColor colorWithWhite:0.16 alpha:1];
    stopButton.layer.cornerRadius = 8;
    [stopButton setTitle:@"STOP STREAMING"
        forState:UIControlStateNormal];
    [stopButton setTitleColor:[UIColor whiteColor]
        forState:UIControlStateNormal];
    stopButton.titleLabel.font = [UIFont boldSystemFontOfSize:14];
    [stopButton addTarget:self
        action:@selector(toggleStream)
        forControlEvents:UIControlEventTouchUpInside];
    [screen addSubview:stopButton];

    self.streamView = screen;
    self.streamStatus = status;

    self.settingsScroll.hidden = YES;
    [self.view addSubview:screen];
}

- (void)showSettingsScreen {
    [self.streamView removeFromSuperview];
    self.streamView = nil;
    self.settingsScroll.hidden = NO;
}

- (void)qualityChanged:(UISlider *)slider {
    NSInteger value = (NSInteger)(slider.value * 100);
    self.qualityLabel.text = [NSString stringWithFormat:@"%ld%%", (long)value];
}

- (void)setSettingsEnabled:(BOOL)enabled {
    self.cameraControl.enabled = enabled;
    self.resolutionControl.enabled = enabled;
    self.fpsControl.enabled = enabled;
    self.qualitySlider.enabled = enabled;
    self.portField.enabled = enabled;
}

- (void)toggleStream {
    [self.portField resignFirstResponder];

    if (self.streamer.running) {
        [self.streamer stop];

        [self.toggle setTitle:@"START WEBCAM" forState:UIControlStateNormal];
        self.status.text = @"● Stopped";
        self.status.textColor = [UIColor whiteColor];
        self.toggle.backgroundColor =
            [UIColor colorWithRed:0.15 green:0.50 blue:1 alpha:1];

        [self setSettingsEnabled:YES];
        [self showSettingsScreen];
        return;
    }

    NSInteger port = [self.portField.text integerValue];

    if (port < 1024 || port > 65535) {
        self.status.text = @"Invalid port · Use 1024-65535";
        self.status.textColor = [UIColor redColor];
        return;
    }

    self.streamer.frontCamera =
        (self.cameraControl.selectedSegmentIndex == 1);

    self.streamer.resolution =
        (self.resolutionControl.selectedSegmentIndex == 1) ? 720 : 480;

    NSInteger fpsValues[] = {15, 24, 30};
    NSInteger fpsIndex = self.fpsControl.selectedSegmentIndex;
    if (fpsIndex < 0 || fpsIndex > 2) fpsIndex = 0;

    self.streamer.fps = fpsValues[fpsIndex];
    self.streamer.jpegQuality = self.qualitySlider.value;
    self.streamer.port = port;

    NSError *error = nil;

    if ([self.streamer start:&error]) {
        [self.toggle setTitle:@"STOP WEBCAM" forState:UIControlStateNormal];
        self.toggle.backgroundColor =
            [UIColor colorWithRed:0.85 green:0.20 blue:0.22 alpha:1];

        self.status.text = [NSString stringWithFormat:@"● Ready · TCP %ld",
            (long)port];
        self.status.textColor =
            [UIColor colorWithRed:0.35 green:0.90 blue:0.55 alpha:1];

        [self setSettingsEnabled:NO];
        [self showStreamingScreen];
    } else {
        self.status.text = error.localizedDescription ?: @"Unable to start";
        self.status.textColor = [UIColor redColor];
    }
}

- (BOOL)textFieldShouldReturn:(UITextField *)textField {
    [textField resignFirstResponder];
    return YES;
}

@end
