"""What messages say, per kind and language."""

TEXTS = {
    ("reminder", "de"): "Ihr Paket wartet noch im Fach {compartment}.",
    ("reminder", "fr"): "Votre colis attend toujours, casier {compartment}.",
    ("reminder", "it"): "Il suo pacco attende ancora, scomparto {compartment}.",
}


def text_for(row):
    return TEXTS[row.kind, row.language].format(compartment=row.compartment)
