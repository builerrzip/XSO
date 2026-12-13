#!/usr/bin/env python3
"""Katalog izin Android dan penyisip manifest untuk Apk Builder.

  perms.py manifest MANIFEST.xml VARS.json   sisipkan <uses-permission> dan <uses-feature>
  perms.py array    OUT.xml      VARS.json   tulis string-array apkb_permissions
  perms.py catalog                           cetak katalog sebagai JSON

VARS.json membawa kunci PERMS berisi nama pendek dipisah koma, contoh
"INTERNET,CAMERA". Nama di luar katalog diabaikan, jadi isi config.json
tidak bisa menyelipkan atribut atau elemen XML lain ke manifest.
"""
import json
import os
import re
import sys

# (nama, keterangan, sensitif, maxSdkVersion atau 0)
GROUPS = [
    ("net", "Jaringan", [
        ("INTERNET", "Akses internet", 0, 0),
        ("ACCESS_NETWORK_STATE", "Lihat status jaringan", 0, 0),
        ("ACCESS_WIFI_STATE", "Lihat status Wi-Fi", 0, 0),
        ("CHANGE_WIFI_STATE", "Ubah status Wi-Fi", 0, 0),
        ("CHANGE_NETWORK_STATE", "Ubah konektivitas jaringan", 0, 0),
        ("NEARBY_WIFI_DEVICES", "Perangkat Wi-Fi terdekat", 0, 0),
    ]),
    ("loc", "Lokasi", [
        ("ACCESS_FINE_LOCATION", "Lokasi presisi (GPS)", 0, 0),
        ("ACCESS_COARSE_LOCATION", "Lokasi perkiraan", 0, 0),
        ("ACCESS_BACKGROUND_LOCATION", "Lokasi di latar belakang", 1, 0),
        ("ACCESS_MEDIA_LOCATION", "Lokasi dari metadata foto", 0, 0),
    ]),
    ("cam", "Kamera dan mikrofon", [
        ("CAMERA", "Kamera", 0, 0),
        ("RECORD_AUDIO", "Rekam suara", 0, 0),
        ("MODIFY_AUDIO_SETTINGS", "Ubah pengaturan audio", 0, 0),
    ]),
    ("sto", "Penyimpanan dan media", [
        ("READ_EXTERNAL_STORAGE", "Baca penyimpanan (Android 12 ke bawah)", 0, 32),
        ("WRITE_EXTERNAL_STORAGE", "Tulis penyimpanan (Android 9 ke bawah)", 0, 28),
        ("READ_MEDIA_IMAGES", "Baca foto (Android 13+)", 0, 0),
        ("READ_MEDIA_VIDEO", "Baca video (Android 13+)", 0, 0),
        ("READ_MEDIA_AUDIO", "Baca audio (Android 13+)", 0, 0),
        ("READ_MEDIA_VISUAL_USER_SELECTED", "Foto dan video pilihan (Android 14+)", 0, 0),
        ("MANAGE_EXTERNAL_STORAGE", "Kelola semua file", 1, 0),
    ]),
    ("con", "Kontak dan akun", [
        ("READ_CONTACTS", "Baca kontak", 0, 0),
        ("WRITE_CONTACTS", "Ubah kontak", 0, 0),
        ("GET_ACCOUNTS", "Daftar akun di perangkat", 0, 0),
    ]),
    ("cal", "Kalender", [
        ("READ_CALENDAR", "Baca kalender", 0, 0),
        ("WRITE_CALENDAR", "Ubah kalender", 0, 0),
    ]),
    ("tel", "Telepon", [
        ("READ_PHONE_STATE", "Status telepon", 0, 0),
        ("READ_PHONE_NUMBERS", "Nomor telepon perangkat", 0, 0),
        ("CALL_PHONE", "Lakukan panggilan", 0, 0),
        ("ANSWER_PHONE_CALLS", "Jawab panggilan", 0, 0),
        ("ADD_VOICEMAIL", "Tambah pesan suara", 0, 0),
        ("USE_SIP", "Panggilan SIP", 0, 0),
        ("MANAGE_OWN_CALLS", "Kelola panggilan milik aplikasi", 0, 0),
        ("READ_CALL_LOG", "Baca riwayat panggilan", 1, 0),
        ("WRITE_CALL_LOG", "Ubah riwayat panggilan", 1, 0),
    ]),
    ("sms", "SMS dan MMS", [
        ("SEND_SMS", "Kirim SMS", 1, 0),
        ("READ_SMS", "Baca SMS", 1, 0),
        ("RECEIVE_SMS", "Terima SMS", 1, 0),
        ("RECEIVE_MMS", "Terima MMS", 1, 0),
        ("RECEIVE_WAP_PUSH", "Terima WAP push", 1, 0),
    ]),
    ("bt", "Bluetooth dan perangkat sekitar", [
        ("BLUETOOTH", "Bluetooth (lama)", 0, 0),
        ("BLUETOOTH_ADMIN", "Kelola Bluetooth (lama)", 0, 0),
        ("BLUETOOTH_CONNECT", "Sambung perangkat Bluetooth", 0, 0),
        ("BLUETOOTH_SCAN", "Cari perangkat Bluetooth", 0, 0),
        ("BLUETOOTH_ADVERTISE", "Siarkan Bluetooth", 0, 0),
        ("NFC", "NFC", 0, 0),
        ("TRANSMIT_IR", "Pemancar inframerah", 0, 0),
        ("UWB_RANGING", "Ultra-wideband", 0, 0),
    ]),
    ("sen", "Sensor dan biometrik", [
        ("BODY_SENSORS", "Sensor tubuh", 0, 0),
        ("BODY_SENSORS_BACKGROUND", "Sensor tubuh di latar belakang", 1, 0),
        ("ACTIVITY_RECOGNITION", "Deteksi aktivitas fisik", 0, 0),
        ("HIGH_SAMPLING_RATE_SENSORS", "Sensor laju tinggi", 0, 0),
        ("USE_BIOMETRIC", "Biometrik", 0, 0),
        ("USE_FINGERPRINT", "Sidik jari (lama)", 0, 0),
    ]),
    ("sys", "Notifikasi dan latar belakang", [
        ("POST_NOTIFICATIONS", "Tampilkan notifikasi (Android 13+)", 0, 0),
        ("VIBRATE", "Getar", 0, 0),
        ("WAKE_LOCK", "Cegah layar dan CPU tidur", 0, 0),
        ("RECEIVE_BOOT_COMPLETED", "Jalan saat perangkat menyala", 0, 0),
        ("FOREGROUND_SERVICE", "Layanan latar depan", 0, 0),
        ("FOREGROUND_SERVICE_DATA_SYNC", "Layanan latar depan: sinkron data", 0, 0),
        ("FOREGROUND_SERVICE_LOCATION", "Layanan latar depan: lokasi", 0, 0),
        ("FOREGROUND_SERVICE_MEDIA_PLAYBACK", "Layanan latar depan: media", 0, 0),
        ("FOREGROUND_SERVICE_CAMERA", "Layanan latar depan: kamera", 0, 0),
        ("FOREGROUND_SERVICE_MICROPHONE", "Layanan latar depan: mikrofon", 0, 0),
        ("FOREGROUND_SERVICE_CONNECTED_DEVICE", "Layanan latar depan: perangkat", 0, 0),
        ("FOREGROUND_SERVICE_SPECIAL_USE", "Layanan latar depan: khusus", 0, 0),
        ("SCHEDULE_EXACT_ALARM", "Alarm tepat waktu", 0, 0),
        ("USE_EXACT_ALARM", "Alarm tepat waktu (tanpa konfirmasi)", 0, 0),
        ("USE_FULL_SCREEN_INTENT", "Notifikasi layar penuh", 0, 0),
        ("ACCESS_NOTIFICATION_POLICY", "Akses mode jangan ganggu", 0, 0),
        ("REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "Minta lepas hemat baterai", 0, 0),
    ]),
    ("oth", "Sistem dan lainnya", [
        ("DISABLE_KEYGUARD", "Nonaktifkan kunci layar", 0, 0),
        ("SET_WALLPAPER", "Ganti wallpaper", 0, 0),
        ("EXPAND_STATUS_BAR", "Buka bilah status", 0, 0),
        ("BROADCAST_STICKY", "Siaran sticky", 0, 0),
        ("REORDER_TASKS", "Atur urutan tugas", 0, 0),
        ("GET_TASKS", "Daftar tugas (lama)", 0, 0),
        ("KILL_BACKGROUND_PROCESSES", "Hentikan proses latar", 0, 0),
        ("INSTALL_SHORTCUT", "Pasang pintasan", 0, 0),
        ("FLASHLIGHT", "Senter", 0, 0),
        ("READ_SYNC_SETTINGS", "Baca pengaturan sinkron", 0, 0),
        ("WRITE_SYNC_SETTINGS", "Ubah pengaturan sinkron", 0, 0),
        ("READ_SYNC_STATS", "Baca statistik sinkron", 0, 0),
        ("WRITE_SETTINGS", "Ubah pengaturan sistem", 0, 0),
        ("REQUEST_DELETE_PACKAGES", "Minta hapus aplikasi", 0, 0),
        ("SYSTEM_ALERT_WINDOW", "Tampil di atas aplikasi lain", 1, 0),
        ("REQUEST_INSTALL_PACKAGES", "Pasang aplikasi lain", 1, 0),
        ("QUERY_ALL_PACKAGES", "Lihat semua aplikasi terpasang", 1, 0),
        ("PACKAGE_USAGE_STATS", "Statistik pemakaian aplikasi", 1, 0),
    ]),
]

CATALOG = {n: (n, lab, sens, mx) for _k, _t, items in GROUPS for (n, lab, sens, mx) in items}

# izin -> fitur perangkat yang ditandai tidak wajib, supaya APK tetap terpasang
# di perangkat yang tidak punya perangkat kerasnya
_TEL = ["android.hardware.telephony"]
FEATURES = {
    "CAMERA": ["android.hardware.camera", "android.hardware.camera.autofocus"],
    "RECORD_AUDIO": ["android.hardware.microphone"],
    "ACCESS_FINE_LOCATION": ["android.hardware.location", "android.hardware.location.gps"],
    "ACCESS_COARSE_LOCATION": ["android.hardware.location"],
    "BLUETOOTH": ["android.hardware.bluetooth"],
    "BLUETOOTH_ADMIN": ["android.hardware.bluetooth"],
    "BLUETOOTH_CONNECT": ["android.hardware.bluetooth"],
    "BLUETOOTH_SCAN": ["android.hardware.bluetooth", "android.hardware.bluetooth_le"],
    "BLUETOOTH_ADVERTISE": ["android.hardware.bluetooth_le"],
    "NFC": ["android.hardware.nfc"],
    "TRANSMIT_IR": ["android.hardware.consumerir"],
    "USE_FINGERPRINT": ["android.hardware.fingerprint"],
    "UWB_RANGING": ["android.hardware.uwb"],
    "ACCESS_WIFI_STATE": ["android.hardware.wifi"],
    "CHANGE_WIFI_STATE": ["android.hardware.wifi"],
    "CALL_PHONE": _TEL, "ANSWER_PHONE_CALLS": _TEL, "READ_PHONE_NUMBERS": _TEL,
    "ADD_VOICEMAIL": _TEL, "READ_CALL_LOG": _TEL, "WRITE_CALL_LOG": _TEL,
    "SEND_SMS": _TEL, "READ_SMS": _TEL, "RECEIVE_SMS": _TEL,
    "RECEIVE_MMS": _TEL, "RECEIVE_WAP_PUSH": _TEL,
}


def selected(vars_path):
    with open(vars_path, encoding="utf-8") as f:
        raw = str(json.load(f).get("PERMS", ""))
    out = []
    for n in raw.split(","):
        n = n.strip()
        if not n or n in out:
            continue
        if n in CATALOG:
            out.append(n)
        else:
            print("::warning::izin tidak dikenal dan dilewati: %s" % n[:60])
    return out


def patch_manifest(path, names):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    have = set(re.findall(r'<uses-permission[^>]*android:name="android\.permission\.([A-Z0-9_]+)"', s))
    feats_have = set(re.findall(r'<uses-feature[^>]*android:name="([a-z0-9._]+)"', s))
    lines = []
    for n in names:
        if n in have:
            continue
        mx = CATALOG[n][3]
        attr = ' android:maxSdkVersion="%d"' % mx if mx else ""
        lines.append('<uses-permission android:name="android.permission.%s"%s />' % (n, attr))
    for n in names:
        for feat in FEATURES.get(n, []):
            if feat in feats_have:
                continue
            feats_have.add(feat)
            lines.append('<uses-feature android:name="%s" android:required="false" />' % feat)
    if lines and "<application" in s:
        s = s.replace("<application", "\n    ".join(lines) + "\n    <application", 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(s)
    return len(lines)


def write_array(path, names):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    items = "".join("        <item>android.permission.%s</item>\n" % n for n in names)
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                '    <string-array name="apkb_permissions">\n%s    </string-array>\n</resources>\n' % items)


def catalog_json():
    return [{"k": k, "t": t, "i": [[n, lab, sens] for (n, lab, sens, _mx) in items]} for k, t, items in GROUPS]


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "catalog":
        print(json.dumps(catalog_json(), ensure_ascii=False, separators=(",", ":")))
        return
    if len(sys.argv) != 4 or sys.argv[1] not in ("manifest", "array"):
        sys.exit("pemakaian: perms.py manifest|array FILE VARS.json | perms.py catalog")
    names = selected(sys.argv[3])
    if sys.argv[1] == "manifest":
        n = patch_manifest(sys.argv[2], names)
        print("[apkb] izin: %d dipilih, %d baris ditambahkan ke manifest" % (len(names), n))
    else:
        write_array(sys.argv[2], names)


if __name__ == "__main__":
    main()
