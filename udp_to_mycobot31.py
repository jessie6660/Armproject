# file: udp_to_mycobot320.py
import json, socket, time, sys
from pymycobot.mycobot320 import MyCobot320
from serial.tools import list_ports

UDP_IP   = "0.0.0.0"
UDP_PORT = 1337
DEFAULT_SPEED = 30

CANDIDATE_PORTS = ["/dev/ttyUSB0","/dev/ttyACM0","/dev/ttyAMA0"]

def find_port():
    ports = [p.device for p in list_ports.comports()]
    for c in CANDIDATE_PORTS:
        if c in ports:
            return c
    return ports[0] if ports else None

def clamp(v, lo, hi): return max(lo, min(hi, v))

def main():
    port = find_port()
    if not port:
        print("[UDP2MC320] No serial ports found!", flush=True)
        sys.exit(1)
    print(f"[UDP2MC320] Using serial port: {port}", flush=True)

    mc = MyCobot320(port, 115200)
    time.sleep(0.5)
    mc.power_on(); time.sleep(0.5)
    mc.send_coords([220,0,360,0,0,0], DEFAULT_SPEED, 0)
    time.sleep(1)
    print("[UDP2MC320] Robot ready.", flush=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    print(f"[UDP2MC320] Listening on {UDP_IP}:{UDP_PORT}", flush=True)

    while True:
        data, addr = sock.recvfrom(2048)
        txt = data.decode("utf-8", errors="ignore").strip()
        print(f"[RX] {addr}: {txt}", flush=True)
        try:
            j = json.loads(txt)
        except Exception as e:
            print("[UDP2MC320] Bad JSON:", e, flush=True); continue

        try:
            x,y,z = float(j["x"]), float(j["y"]), float(j["z"])
            rx,ry,rz = float(j.get("rx",0)), float(j.get("ry",0)), float(j.get("rz",0))
            sp = int(j.get("speed", DEFAULT_SPEED))
            md = int(j.get("mode", 0))
        except Exception as e:
            print("[UDP2MC320] Missing/invalid key:", e, flush=True); continue

        x = clamp(x,  50, 400)
        y = clamp(y, -300, 300)
        z = clamp(z, 150, 500)
        rx = clamp(rx, -180, 180); ry = clamp(ry, -180, 180); rz = clamp(rz, -180, 180)
        sp = clamp(sp, 1, 100);    md = 0 if md == 0 else 1

        try:
            mc.send_coords([x,y,z,rx,ry,rz], sp, md)
        except Exception as e:
            print("[UDP2MC320] send_coords error:", e, flush=True)

if __name__ == "__main__":
    main()
