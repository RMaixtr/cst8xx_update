from periphery import I2C
import os
import gpio
import time
from cst816hw import app_bin

if not os.path.exists("/sys/class/gpio/gpio10"):
    os.system("echo 10 > /sys/class/gpio/export")
gpio.setup(10, gpio.OUT)
i2c = I2C("/dev/i2c-0")

boot_addr = 0x6a
# i2cdetect -y -r 0
def enter_bootmode():
    gpio.write(10, gpio.LOW)
    time.sleep(0.01)
    gpio.write(10, gpio.HIGH)
    time.sleep(0.01)

    msgs = [I2C.Message([0xa0, 0x01, 0xab]), I2C.Message([0xa0, 0x03], read=True)]
    i2c.transfer(boot_addr, msgs)
    return msgs[1].data[1] == 0xc1

def read_checksum():
    if not enter_bootmode():
        return False

    msgs = [I2C.Message([0xa0, 0x03, 0x00])]
    i2c.transfer(boot_addr, msgs)
    time.sleep(0.5)
    msgs = [I2C.Message([0xa0, 0x08]), I2C.Message([0xa0, 0x08], read=True)]
    i2c.transfer(boot_addr, msgs)
    return (msgs[1].data[0] << 8) | msgs[1].data[1]
    
def update():
    if not enter_bootmode():
        return False

    start_addr = (app_bin[0] << 8) | app_bin[1]
    length     = (app_bin[2] << 8) | app_bin[3]
    checksum   = (app_bin[4] << 8) | app_bin[5]
    now_checksum = read_checksum()
    if now_checksum != checksum:
        if not enter_bootmode():
            return False
        tmp_bin = app_bin[6:]
        for i in range(int(len(app_bin)/512)):
            msgs = [I2C.Message([0xa0, 0x14, start_addr&0xff, start_addr>>8])]
            i2c.transfer(boot_addr, msgs)
            time.sleep(0.002)
            msgs = [I2C.Message([0xa0, 0x18] + tmp_bin[:512])]
            i2c.transfer(boot_addr, msgs)
            time.sleep(0.004)
            msgs = [I2C.Message([0xa0, 0x04, 0xee])]
            i2c.transfer(boot_addr, msgs)
            time.sleep(0.1)
            msgs = [I2C.Message([0xa0, 0x05]), I2C.Message([0x00], read=True)]
            i2c.transfer(boot_addr, msgs)
            time.sleep(0.01)
            tmp_bin = tmp_bin[512:]
            start_addr += 512
    print(checksum, now_checksum)

update()
# enter_bootmode()
# print(read_checksum())
