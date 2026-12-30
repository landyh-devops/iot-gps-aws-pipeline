"""Lambda : reçoit les messages GPS (Flespi -> AWS IoT Core), les valide et les enregistre dans DynamoDB."""

import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

_table = None


def get_table():
    """Crée la connexion DynamoDB une seule fois (réutilisée entre les appels)."""
    global _table
    if _table is None:
        import boto3  # importé ici pour pouvoir tester sans boto3
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def parse_message(msg):
    """Extrait les champs utiles d'un message Flespi. Lève ValueError si le message est invalide."""
    device = msg.get("ident")
    lat = msg.get("position.latitude")
    lon = msg.get("position.longitude")
    speed = msg.get("position.speed", 0)
    ts = msg.get("timestamp")

    if not device:
        raise ValueError("identifiant du traceur manquant")
    if lat is None or lon is None or ts is None:
        raise ValueError("position ou horodatage manquant")
    if not (-90 <= float(lat) <= 90 and -180 <= float(lon) <= 180):
        raise ValueError(f"coordonnées hors limites : {lat}, {lon}")
    if float(speed) < 0:
        raise ValueError(f"vitesse négative : {speed}")

    return {
        "device_id": str(device),
        "timestamp": int(float(ts)),  # secondes depuis 1970 (UTC)
        "datetime_utc": datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat(),
        # DynamoDB n'accepte pas les float : conversion en Decimal
        "latitude": Decimal(str(lat)),
        "longitude": Decimal(str(lon)),
        "speed_kmh": Decimal(str(speed)),
    }


def lambda_handler(event, context=None, table=None):
    """Point d'entrée. Accepte un message seul ou une liste de messages."""
    table = table or get_table()
    messages = event if isinstance(event, list) else [event]
    saved, rejected = 0, 0

    for msg in messages:
        try:
            item = parse_message(msg)
        except (ValueError, TypeError) as err:
            rejected += 1
            logger.warning("Message rejeté (%s) : %s", err, json.dumps(msg, default=str))
            continue
        table.put_item(Item=item)
        saved += 1

    logger.info("Enregistrés : %d, rejetés : %d", saved, rejected)
    return {"saved": saved, "rejected": rejected}
