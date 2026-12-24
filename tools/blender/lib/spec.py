"""Shared dimensions so separately exported parts line up (scooter <-> rider)."""

# Scooter (Blender coords, front = +Y): short, stubby toy scooter with big fat wheels
WHEEL_R = 0.30
WHEEL_FRONT = (0.0, 0.64, WHEEL_R)
WHEEL_REAR = (0.0, -0.60, WHEEL_R)
FLOOR_Z = 0.50                       # top of floorboard
SEAT = (0.0, -0.30, 0.78)            # seat contact point (SeatSocket)
HANDLEBAR_PIVOT = (0.0, 0.42, 1.02)  # on the (vertical) steering axis
GRIP = (0.31, 0.20, 1.10)            # +x grip centre (mirror for -x); bars sweep back to the stubby arms
BOX_ORIGIN = (0.0, -0.86, 0.73)      # bottom-centre of delivery box (sits on the body tail)
BOX_SIZE = (0.58, 0.52, 0.50)
HEADLIGHT = (0.0, 0.55, 0.80)

# Cyclist bike
BIKE_WHEEL_R = 0.34
BIKE_WHEEL_FRONT = (0.0, 0.56, BIKE_WHEEL_R)
BIKE_WHEEL_REAR = (0.0, -0.52, BIKE_WHEEL_R)
BIKE_SADDLE = (0.0, -0.22, 0.98)
BIKE_CRANK = (0.0, 0.02, 0.30)
BIKE_GRIP = (0.27, 0.30, 1.16)
