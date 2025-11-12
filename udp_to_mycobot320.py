import json
import socket
import sys
import time


from pymycobot.mycobot320 import MyCobot320

# ==== 串口 & 机械臂参数，请按你的实际修改 ====
PORT = "/dev/ttyAMA0"      # 或 "/dev/ttyUSB0" 等
BAUD = 115200
DEFAULT_SPEED = 30         # 1-100

# ==== UDP 监听 ====
UDP_IP = "0.0.0.0"
UDP_PORT = 1337            # Unity 那边要发到这个端口

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def main():
    print(f"[UDP2MC320] Connecting MyCobot320 on {PORT} {BAUD} ...")
    mc = MyCobot320(PORT, BAUD)
    time.sleep(1)

    mc.power_on()
    time.sleep(0.5)
    # 可选：给一个安全初始姿态（按自己环境改）
    mc.send_angles([0, -30, 60, 0, 90, 0], DEFAULT_SPEED)
    time.sleep(1)
    print("[UDP2MC320] MyCobot ready.")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    print(f"[UDP2MC320] Listening on {UDP_IP}:{UDP_PORT}")

    while True:
        try:
            data, addr = sock.recvfrom(1024)
        except KeyboardInterrupt:
            break

        try:
            msg = data.decode("utf-8").strip()
            j = json.loads(msg)
        except Exception as e:
            print("[UDP2MC320] Bad JSON:", e, repr(data))
            continue

        try:
            x  = float(j["x"])
            y  = float(j["y"])
            z  = float(j["z"])
            rx = float(j.get("rx", 0))
            ry = float(j.get("ry", 0))
            rz = float(j.get("rz", 0))
            sp = int(j.get("speed", DEFAULT_SPEED))
            md = int(j.get("mode", 0))
        except KeyError as e:
            print("[UDP2MC320] Missing key:", e, j)
            continue
        except ValueError as e:
            print("[UDP2MC320] Value error:", e, j)
            continue

        # 基本限幅，防止乱跑（按你实际空间改）
        x = clamp(x,  50, 400)
        y = clamp(y, -300, 300)
        z = clamp(z, 150, 500)
        rx = clamp(rx, -180, 180)
        ry = clamp(ry, -180, 180)
        rz = clamp(rz, -180, 180)
        sp = clamp(sp, 1, 100)
        md = 0 if md == 0 else 1

        try:
            mc.send_coords([x, y, z, rx, ry, rz], sp, md)
            # print(f"[UDP2MC320] -> {x:.1f} {y:.1f} {z:.1f} / {rx:.1f} {ry:.1f} {rz:.1f}")
        except Exception as e:
            print("[UDP2MC320] send_coords error:", e)

    print("[UDP2MC320] Exit.")
    mc.power_off()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("[UDP2MC320] Fatal:", e)
        sys.exit(1)
