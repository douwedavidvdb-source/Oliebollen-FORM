import os
import csv
from datetime import datetime

from flask import Flask, render_template, request, redirect

app = Flask(__name__)

# ----------------- PRIJSINSTELLINGEN -----------------

# prijs per oliebol als je minder dan 10 bestelt
PRICE_SINGLE = 1.50
# prijs per oliebol als je 10 of meer bestelt
PRICE_DISCOUNT = 1.25
DISCOUNT_THRESHOLD = 10  # vanaf dit aantal geldt korting

# bezorgopties
DELIVERY_OPTIONS = {
    "afhalen": {
        "label": "Zelf afhalen (gratis)",
        "cost": 0.0,
    },
    "suwald_tytsjerk": {
        "label": "Bezorgen in Suwâld of Tytsjerk (+ €1,00)",
        "cost": 1.0,
    },
    "tytsjerksteradiel": {
        "label": "Bezorgen in Tytsjerksteradiel (+ €2,50)",
        "cost": 2.5,
    },
}

PAYMENT_URL = "https://betaalverzoek.knab.nl/lA-5jc0ccokaCuSv"
CSV_FILE = "bestellingen.csv"


# ----------------- HULPFUNCTIE CSV -----------------


def save_to_csv(order: dict) -> None:
    """Sla bestelling op in bestellingen.csv."""
    file_exists = os.path.isfile(CSV_FILE)

    fieldnames = [
        "timestamp",
        "voornaam",
        "achternaam",
        "email",
        "dorp",
        "straat",
        "huisnummer",
        "smaak",
        "aantal",
        "bezorgoptie",
        "prijs_per_stuk",
        "oliebollen_subtotaal",
        "bezorgkosten",
        "totaal",
    ]

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()

        writer.writerow(
            {
                "timestamp": datetime.now().isoformat(sep=" ", timespec="seconds"),
                **order,
            }
        )


# ----------------- ROUTE -----------------


@app.route("/", methods=["GET", "POST"])
def index():
    error = None

    # standaard waarden voor formulier
    form_data = {
        "voornaam": "",
        "achternaam": "",
        "email": "",
        "dorp": "",
        "straat": "",
        "huisnummer": "",
        "smaak": "naturel",
        "aantal": 10,
        "bezorgoptie": "afhalen",
    }

    prijs_per_stuk = None
    oliebollen_subtotaal = None
    bezorgkosten = None
    totaal = None

    if request.method == "POST":
        try:
            # contactgegevens
            form_data["voornaam"] = request.form.get("voornaam", "").strip()
            form_data["achternaam"] = request.form.get("achternaam", "").strip()
            form_data["email"] = request.form.get("email", "").strip()

            # adres
            form_data["dorp"] = request.form.get("dorp", "").strip()
            form_data["straat"] = request.form.get("straat", "").strip()
            form_data["huisnummer"] = request.form.get("huisnummer", "").strip()

            # bestelling
            form_data["smaak"] = request.form.get("smaak", "naturel")
            form_data["bezorgoptie"] = request.form.get("bezorgoptie", "afhalen")
            form_data["aantal"] = int(request.form.get("aantal", "0"))

            if form_data["aantal"] <= 0:
                raise ValueError("Aantal oliebollen moet groter dan 0 zijn.")

            # prijs per stuk bepalen
            if form_data["aantal"] >= DISCOUNT_THRESHOLD:
                prijs_per_stuk = PRICE_DISCOUNT
            else:
                prijs_per_stuk = PRICE_SINGLE

            oliebollen_subtotaal = form_data["aantal"] * prijs_per_stuk

            # bezorgkosten
            delivery = DELIVERY_OPTIONS.get(form_data["bezorgoptie"])
            if delivery is None:
                raise ValueError("Onbekende bezorgoptie.")
            bezorgkosten = delivery["cost"]

            totaal = oliebollen_subtotaal + bezorgkosten

            # bestelling opslaan
            order_row = {
                "voornaam": form_data["voornaam"],
                "achternaam": form_data["achternaam"],
                "email": form_data["email"],
                "dorp": form_data["dorp"],
                "straat": form_data["straat"],
                "huisnummer": form_data["huisnummer"],
                "smaak": form_data["smaak"],
                "aantal": form_data["aantal"],
                "bezorgoptie": DELIVERY_OPTIONS[form_data["bezorgoptie"]]["label"],
                "prijs_per_stuk": prijs_per_stuk,
                "oliebollen_subtotaal": oliebollen_subtotaal,
                "bezorgkosten": bezorgkosten,
                "totaal": totaal,
            }
            save_to_csv(order_row)

            # ✅ NA HET OPSLAAN: doorsturen naar Knab-betaallink
            return redirect(PAYMENT_URL)


        except ValueError as e:
            error = str(e)
        except Exception:
            error = "Er ging iets mis bij het verwerken van de bestelling."

    return render_template(
        "form.html",
        form_data=form_data,
        error=error,
        prijs_single=PRICE_SINGLE,
        prijs_discount=PRICE_DISCOUNT,
        discount_threshold=DISCOUNT_THRESHOLD,
        delivery_options=DELIVERY_OPTIONS,
        prijs_per_stuk=prijs_per_stuk,
        oliebollen_subtotaal=oliebollen_subtotaal,
        bezorgkosten=bezorgkosten,
        totaal=totaal,
    )


if __name__ == "__main__":
    app.run(debug=True)
