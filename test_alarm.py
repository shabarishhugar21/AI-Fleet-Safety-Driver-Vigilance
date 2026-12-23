

import winsound
import time

print("Testing alarm...")

for i in range(5):
    winsound.Beep(1800, 700)
    time.sleep(0.2)

print("Alarm test completed!")
