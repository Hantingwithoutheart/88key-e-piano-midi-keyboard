"""
MIDI钢琴输入法 - 最小可行原型（MVP）
核心功能：监听MIDI钢琴按键，将60-66号键映射为a-g，模拟键盘输入
"""
import mido
import time
from pynput.keyboard import Controller, Key
from collections import defaultdict


Key_Mapping = {
    54: 'number_control',
    55: Key.ctrl,
    56: Key.enter,
    57: Key.backspace,
    58: Key.shift,
    59: Key.space,
    60: 'c',
    61: 'p',
    62: 'd',
    63: 'q',
    64: 'e',
    65: 'f',
    66: 'r',
    67: 'g',
    68: 's',
    69: 'a',
    70: 't',
    71: 'b',
    72: 'h',
    73: 'u',
    74: 'i',
    75: 'v',
    76: 'j',
    77: 'k',
    78: 'w',
    79: 'l',
    80: 'x',
    81: 'm',
    82: 'y',
    83: 'n',
    84: 'o',
    85: 'z'
}

Key_number_Mapping = {
    60: '0',
    61: '1',
    62: '2',
    63: '3',
    64: '4',
    65: '5',
    66: '6',
    67: '7',
    68: '8',
    69: '9',

}

# capital_key_mapping = {
#     59: ' ',
#     60: 'C',
#     61: 'P',
#     62: 'D',
#     63: 'Q',
#     64: 'E',
#     65: 'F',
#     66: 'R',
#     67: 'G',
#     68: 'S',
#     69: 'A',
#     70: 'T',
#     71: 'B',
#     72: 'H',
#     73: 'U',
#     74: 'I',
#     75: 'V',
#     76: 'J',
#     77: 'K',
#     78: 'W',
#     79: 'L',
#     80: 'X',
#     81: 'M',
#     82: 'Y',
#     83: 'N',
#     84: 'O',
#     85: 'Z'
# }

DEBOUNCE_MS=50  # 防抖时间，单位毫秒

keyboard=Controller()
pressed_keys=defaultdict(bool)
last_pressed_time=defaultdict(float)
shift_pressed=False
ctrl_pressed=False
number_control_pressed=False
DEBUG = True



def list_midi_devices():
    """列出所有可用的MIDI输入设备，返回设备名称列表"""
    devices = mido.get_input_names()
    for idx, name in enumerate(devices):
        print(f"  [{idx}] {name}")
    return devices


def process_midi_message(msg):
    global shift_pressed, ctrl_pressed, number_control_pressed

    current_time = time.time() * 1000  # 当前时间，单位毫秒
    if DEBUG:
        print(f"DEBUG: received msg: {msg}")

    if msg.type == 'note_on' and msg.velocity > 0:
        note = msg.note
        # 防抖
        if current_time - last_pressed_time[note] < DEBOUNCE_MS:
            return

        if note not in Key_Mapping:
            if DEBUG:
                print(f"DEBUG: note {note} not mapped on note_on")
            return

        if pressed_keys[note]:
            return  # 已经按下，忽略重复按下事件

        target = Key_Mapping[note]
        if target == Key.shift:
            shift_pressed = True
            keyboard.press(Key.shift)

        elif target == Key.ctrl:
            ctrl_pressed = True
            keyboard.press(Key.ctrl)

        elif target == 'number_control':
            number_control_pressed = True
            print("Number control activated.")

        elif isinstance(target, str):
            char = target
            # If ctrl is held, send combination (ctrl + key) by pressing the key while ctrl is down.
            if ctrl_pressed and target != 'number_control':
                keyboard.press(char)
                keyboard.release(char)
                print(f"Pressed combination: Ctrl+{char} (MIDI Note: {note})")
            else:
                # number_control maps midi notes 60..69 inclusive
                if number_control_pressed and note in range(60, 70):
                    num_char = Key_number_Mapping.get(note)
                    if num_char is not None:
                        keyboard.type(num_char)
                        print(f"Pressed number: {num_char} (MIDI Note: {note})")
                    else:
                        if DEBUG:
                            print(f"DEBUG: no mapping for number note {note}")
                else:
                    keyboard.type(char.upper() if shift_pressed else char)
                    print(f"Pressed: {char} (MIDI Note: {note})")

        else:
            keyboard.press(target)
            keyboard.release(target)
            print(f"Pressed: {target} (MIDI Note: {note})")

        # update the state
        pressed_keys[note] = True
        last_pressed_time[note] = current_time

    elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
        note = msg.note
        if note == 58 and shift_pressed:
            shift_pressed = False
            keyboard.release(Key.shift)
        if note == 55 and ctrl_pressed:
            ctrl_pressed = False
            keyboard.release(Key.ctrl)
        if note == 54 and number_control_pressed:
            number_control_pressed = False

        if note not in Key_Mapping:
            if DEBUG:
                print(f"DEBUG: note {note} not mapped on note_off")
            return

        if not pressed_keys[note]:
            return  # 已经释放，忽略重复释放事件

        # update the state
        pressed_keys[note] = False
        last_pressed_time[note] = current_time

def main():

    devices = list_midi_devices()
    if not devices:
        print("No MIDI devices found.")
        return
    
    try:
        dev_idx = int(input("Select MIDI device index: "))
        dev_name = devices[dev_idx]
    except (ValueError, IndexError):
        print("Invalid device index.")
        dev_name=devices[0]
    
    try:
        print(f"\nListening on MIDI device: {dev_name}")
        print("Press Ctrl+C to stop.")
        with mido.open_input(dev_name) as inport:
            for msg in inport:
                process_midi_message(msg)
    except KeyboardInterrupt:
        print("\nExiting...")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()

