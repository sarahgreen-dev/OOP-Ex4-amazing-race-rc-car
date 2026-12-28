"""Send wheel and speed to the real car over WiFi (UDP).

The packet is the same as in https://github.com/naomital/my-car-control
"""
import socket
import threading
import time

CAR_IP, CAR_PORT = "172.16.11.1", 23458
BASE_PACKET = bytes.fromhex("ca 47 d5 00 00 00 00 00 66 80 80 80 00 00 80 99")

FLIP_WHEEL = False          # checked on our car: a higher byte turns right
THROTTLE_STOP = 128
THROTTLE_GO = 138           # slow forward
THROTTLE_MAX = 170          # never faster than this
STEER = 64                  # full turn = 128 + or - this
STEER_MAX = 127
SEND_EVERY = 0.05           # seconds, 20 times per second
MAX_SILENCE = 0.3           # seconds without a new command = stop


def build_packet(wheel, speed, throttle=THROTTLE_GO, steer=STEER, boost=0):
    """wheel: 0 = left, 50 = straight, 100 = right. speed: 0 = stop.

    throttle: the byte for any speed above 0. steer: how far the wheels turn.
    boost: extra throttle in a full turn, because turned wheels slow the car down.
    """
    steer = max(0, min(STEER_MAX, steer))
    wheel = max(0, min(100, wheel))
    throttle = round(throttle + max(0, boost) * abs(wheel - 50) / 50)
    throttle = max(THROTTLE_STOP, min(THROTTLE_MAX, throttle))      # never reverse
    if FLIP_WHEEL:
        wheel = 100 - wheel
    packet = bytearray(BASE_PACKET)
    packet[9] = round(128 + (wheel - 50) / 50 * steer)
    packet[10] = throttle if speed > 0 else THROTTLE_STOP
    packet[14] = packet[9] ^ packet[10] ^ packet[11]        # checksum
    return bytes(packet)


STOP = build_packet(50, 0)


class Car:
    def __init__(self, ip=CAR_IP, port=CAR_PORT, throttle=THROTTLE_GO, steer=STEER, boost=0):
        self.throttle, self.steer, self.boost = throttle, steer, boost
        self.address = (ip, port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.command = (STOP, 0.0)          # last packet, and when it was given
        self.running = True
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def send(self, wheel, speed):
        """Give a new command. The background thread sends it."""
        packet = build_packet(wheel, speed, self.throttle, self.steer, self.boost)
        self.command = (packet, time.perf_counter())

    def run(self):
        next_time = time.perf_counter()
        while self.running:
            packet, given = self.command
            if time.perf_counter() - given > MAX_SILENCE:
                packet = STOP
            self.transmit(packet)
            next_time = max(next_time + SEND_EVERY, time.perf_counter())
            time.sleep(max(0, next_time - time.perf_counter()))

    def transmit(self, packet):
        try:
            self.sock.sendto(packet, self.address)
        except OSError:
            pass                            # no network now, the next packet will try again

    def close(self):
        """Stop the car. Sent 10 times because UDP packets can get lost."""
        self.running = False
        self.thread.join()                  # no driving packet after the stop packets
        for _ in range(10):
            self.transmit(STOP)
            time.sleep(SEND_EVERY)
        self.sock.close()
