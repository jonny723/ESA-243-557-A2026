from smbus import SMBus

BUS_I2C = 1
ADRESSE_RADAR = 0x2A

try:
    bus = SMBus(BUS_I2C)
except OSError as erreur:
    print(f"Impossible d’ouvrir le bus I2C {BUS_I2C} : {erreur}")
else:
    try:
        bus.write_quick(ADRESSE_RADAR)
        print(f"Un périphérique répond à l’adresse 0x{ADRESSE_RADAR:02X}.")
    except OSError as erreur:
        print(f"Échec du test à l’adresse 0x{ADRESSE_RADAR:02X} : {erreur}")
    finally:
        bus.close()