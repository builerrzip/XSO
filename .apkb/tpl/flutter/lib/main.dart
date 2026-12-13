import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:webview_flutter_android/webview_flutter_android.dart';

const String kTitle = '@@APP_NAME@@';
const String kStartUrl = '@@START_URL@@';
const bool kAsset = @@IS_ASSET@@;
const bool kWatermark = @@WM@@;
const String kWatermarkText = '@@WM_TEXT@@';
const bool kFullscreen = @@FULL@@;
const String kOrientation = '@@ORIENT@@';
const String kPerms = '@@PERMS@@';

// Izin Android yang dipilih saat build -> izin runtime milik permission_handler.
// Izin khusus (overlay, install paket, kelola semua file, dst) hanya dideklarasikan.
final Map<String, List<Permission>> kPermMap = {
  'CAMERA': [Permission.camera],
  'RECORD_AUDIO': [Permission.microphone],
  'ACCESS_FINE_LOCATION': [Permission.location],
  'ACCESS_COARSE_LOCATION': [Permission.location],
  'READ_EXTERNAL_STORAGE': [Permission.storage],
  'WRITE_EXTERNAL_STORAGE': [Permission.storage],
  'READ_MEDIA_IMAGES': [Permission.photos],
  'READ_MEDIA_VIDEO': [Permission.videos],
  'READ_MEDIA_AUDIO': [Permission.audio],
  'READ_CONTACTS': [Permission.contacts],
  'WRITE_CONTACTS': [Permission.contacts],
  'READ_PHONE_STATE': [Permission.phone],
  'READ_PHONE_NUMBERS': [Permission.phone],
  'CALL_PHONE': [Permission.phone],
  'SEND_SMS': [Permission.sms],
  'READ_SMS': [Permission.sms],
  'RECEIVE_SMS': [Permission.sms],
  'BLUETOOTH_CONNECT': [Permission.bluetoothConnect],
  'BLUETOOTH_SCAN': [Permission.bluetoothScan],
  'BLUETOOTH_ADVERTISE': [Permission.bluetoothAdvertise],
  'BODY_SENSORS': [Permission.sensors],
  'ACTIVITY_RECOGNITION': [Permission.activityRecognition],
  'POST_NOTIFICATIONS': [Permission.notification],
  'NEARBY_WIFI_DEVICES': [Permission.nearbyWifiDevices],
};

final Set<String> kPermSet =
    kPerms.split(',').where((e) => e.isNotEmpty).toSet();

Future<void> askRuntimePermissions() async {
  final want = <Permission>{};
  for (final name in kPermSet) {
    final list = kPermMap[name];
    if (list != null) want.addAll(list);
  }
  if (want.isNotEmpty) {
    await want.toList().request();
  }
  if (kPermSet.contains('ACCESS_BACKGROUND_LOCATION') &&
      await Permission.location.isGranted) {
    await Permission.locationAlways.request();
  }
}

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  if (kOrientation == 'portrait') {
    SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp, DeviceOrientation.portraitDown]);
  } else if (kOrientation == 'landscape') {
    SystemChrome.setPreferredOrientations([DeviceOrientation.landscapeLeft, DeviceOrientation.landscapeRight]);
  }
  if (kFullscreen) {
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  }
  runApp(const WrapperApp());
}

class WrapperApp extends StatelessWidget {
  const WrapperApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: kTitle,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(useMaterial3: true),
      home: const WebPage(),
    );
  }
}

class WebPage extends StatefulWidget {
  const WebPage({super.key});

  @override
  State<WebPage> createState() => _WebPageState();
}

class _WebPageState extends State<WebPage> {
  late final WebViewController _web;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => askRuntimePermissions());
    _web = WebViewController(
      onPermissionRequest: (WebViewPermissionRequest request) {
        final wantsCam = request.types.contains(WebViewPermissionResourceType.camera);
        final wantsMic = request.types.contains(WebViewPermissionResourceType.microphone);
        final ok = (!wantsCam || kPermSet.contains('CAMERA')) &&
            (!wantsMic || kPermSet.contains('RECORD_AUDIO'));
        if (ok) {
          request.grant();
        } else {
          request.deny();
        }
      },
    )
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(Colors.white);
    final platform = _web.platform;
    if (platform is AndroidWebViewController) {
      platform.setMediaPlaybackRequiresUserGesture(false);
      final hasLocation = kPermSet.contains('ACCESS_FINE_LOCATION') ||
          kPermSet.contains('ACCESS_COARSE_LOCATION');
      platform.setGeolocationPermissionsPromptCallbacks(
        onShowPrompt: (request) async =>
            GeolocationPermissionsResponse(allow: hasLocation, retain: true),
      );
    }
    if (kAsset) {
      _web.loadFlutterAsset('assets/www/index.html');
    } else {
      _web.loadRequest(Uri.parse(kStartUrl));
    }
  }

  @override
  Widget build(BuildContext context) {
    final view = Stack(
      children: [
        WebViewWidget(controller: _web),
        if (kWatermark)
          Positioned(
            right: 8,
            bottom: 8,
            child: IgnorePointer(
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: const Color(0xB3000000),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: const Text(
                  kWatermarkText,
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    fontFamily: 'serif',
                  ),
                ),
              ),
            ),
          ),
      ],
    );
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) async {
        if (didPop) return;
        if (await _web.canGoBack()) {
          await _web.goBack();
        } else {
          SystemNavigator.pop();
        }
      },
      child: Scaffold(
        backgroundColor: Colors.white,
        body: kFullscreen ? view : SafeArea(child: view),
      ),
    );
  }
}
