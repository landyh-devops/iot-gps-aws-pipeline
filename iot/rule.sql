-- Règle AWS IoT Core : transmet à la Lambda chaque message publié par Flespi
-- sur les sujets gps/<identifiant_du_traceur>
SELECT * FROM 'gps/+'
