ID_LUMINOSITE_ETAT = 0x320


def decoder_luminosite(donnees: bytes) -> int:
    """Décode les deux octets de la trame LUMINOSITE_ETAT."""
    if len(donnees) != 2:
        raise ValueError("La trame de luminosité doit contenir 2 octets.")

    adc = int.from_bytes(donnees, byteorder="little")
    if adc > 4095:
        raise ValueError(f"Mesure hors plage pour un ADC 12 bits : {adc}")

    return adc