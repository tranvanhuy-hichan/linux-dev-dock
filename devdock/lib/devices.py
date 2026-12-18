"""Thông tin USB, Bluetooth và đầu ra âm thanh từ các công cụ Linux."""
import json
import subprocess


def _read(*command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=4)
        return result.stdout.strip() if result.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def connected():
    devices = []
    for line in _read('lsusb').splitlines():
        parts = line.split(' ID ', 1)
        if len(parts) != 2:
            continue
        _, _, name = parts[1].partition(' ')
        if name and 'root hub' not in name.lower():
            lower = name.lower()
            icon = 'drive-harddisk-usb-symbolic'
            if 'mouse' in lower:
                icon = 'input-mouse-symbolic'
            elif 'keyboard' in lower:
                icon = 'input-keyboard-symbolic'
            elif 'bluetooth' in lower:
                icon = 'bluetooth-symbolic'
            elif 'camera' in lower:
                icon = 'camera-photo-symbolic'
            devices.append((name, 'USB', icon))
    for line in _read('bluetoothctl', 'devices', 'Connected').splitlines():
        prefix, _, rest = line.partition(' ')
        address, _, name = rest.partition(' ')
        if prefix == 'Device' and address:
            devices.append((name or address, 'Bluetooth', 'bluetooth-active-symbolic'))

    default = _read('pactl', 'get-default-sink')
    try:
        sinks = json.loads(_read('pactl', '--format=json', 'list', 'sinks') or '[]')
    except ValueError:
        sinks = []
    audio = []
    for sink in sinks if isinstance(sinks, list) else []:
        name = sink.get('description') or sink.get('name', 'Âm thanh')
        sample = sink.get('sample_specification', '')
        details = ['Mặc định' if sink.get('name') == default else 'Đầu ra']
        if sample:
            details.append(sample)
        if sink.get('mute'):
            details.append('Tắt tiếng')
        audio.append((name, ' · '.join(details), 'audio-speakers-symbolic'))
    return devices, audio
