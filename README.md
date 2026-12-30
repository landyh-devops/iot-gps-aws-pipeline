# iot-gps-aws-pipeline

> **FR** : Pipeline de données GPS : traceurs Teltonika, plateforme Flespi, AWS IoT Core, puis traitement et stockage par une fonction Lambda en Python.
> **EN**: GPS data pipeline: Teltonika trackers, Flespi platform, AWS IoT Core, then processing and storage by a Python Lambda function.

## Contexte et problème

Des traceurs GPS Teltonika devaient remonter leurs positions vers AWS pour être traitées et stockées. Les traceurs parlent un protocole propre au constructeur, que AWS ne comprend pas directement.

## Solution

1. Les traceurs Teltonika envoient leurs données à **Flespi**, qui décode le protocole et produit des messages JSON.
2. Flespi publie ces messages vers **AWS IoT Core** (MQTT, sujet `gps/<identifiant>`).
3. Une **règle IoT Core** transmet chaque message à une fonction **Lambda**.
4. La Lambda vérifie le message (champs présents, coordonnées valides, vitesse positive) puis l’enregistre dans **DynamoDB**. Les messages invalides sont rejetés et journalisés.

## Architecture

```mermaid
flowchart LR
    T[Traceurs Teltonika] -->|protocole Teltonika| F[Flespi]
    F -->|MQTT TLS| I[AWS IoT Core]
    I -->|règle SQL<br>SELECT * FROM 'gps/+'| L[Lambda Python]
    L -->|PutItem| D[(DynamoDB<br>gps-positions)]
    L --> C[CloudWatch Logs]
```

## Contenu

```
lambda/handler.py          code de la Lambda
events/sample_event.json   messages fictifs (un valide, un invalide)
tests/test_handler.py      tests locaux, sans compte AWS
iot/rule.sql               règle IoT Core
iam/lambda-policy.json     politique IAM minimale (moindre privilège)
terraform/                 déploiement de base
```

Exemple de message (fictif) :

```json
{"ident": "352093080000001", "timestamp": 1767225600,
 "position.latitude": -18.8792, "position.longitude": 47.5079, "position.speed": 42}
```

## Tester en local

Aucun compte AWS n’est nécessaire : DynamoDB est remplacé par une fausse table dans les tests.

```bash
git clone https://github.com/landyh-devops/iot-gps-aws-pipeline.git
cd iot-gps-aws-pipeline
python3 -m unittest discover -s tests -v
```

## Déployer sur AWS (bases)

```bash
cd terraform
terraform init
terraform plan
terraform apply
# Tester l'envoi d'un message vers la Lambda :
aws lambda invoke --function-name gps-ingest \
  --payload fileb://../events/sample_event.json --cli-binary-format raw-in-base64-out out.json
cat out.json        # {"saved": 1, "rejected": 1}
```

Côté Flespi, créer un *stream* de type AWS IoT avec le certificat de l’objet IoT, et publier sur le sujet `gps/%ident%`. Penser à `terraform destroy` après un test pour ne pas payer.

## Résultat et ce que j’ai appris

- Flespi évite de développer soi-même le décodage du protocole des traceurs.
- Valider les données avant de les stocker évite de remplir la base de positions fausses.
- La politique IAM ne donne à la Lambda que ce dont elle a besoin : écrire dans une seule table et dans ses logs.

## Pistes d’amélioration

- Envoyer les messages rejetés dans une file SQS pour les analyser.
- Ajouter une alerte en cas de traceur silencieux depuis trop longtemps.
- Afficher les trajets sur une carte.
