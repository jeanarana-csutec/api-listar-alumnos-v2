import boto3
import pymysql
import os
import json


def lambda_handler(event, context):
    connection = None
    ambiente = os.environ.get("STAGE", "").lower()

    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*"
    }

    try:
        if ambiente not in ["dev", "test", "prod"]:
            raise ValueError("STAGE debe ser dev, test o prod")

        # Obtener el secreto del ambiente correspondiente
        sm = boto3.client("secretsmanager")

        response = sm.get_secret_value(
            SecretId=f"rds_mysql_alumnos/{ambiente}"
        )

        datos = json.loads(response["SecretString"])

        # Comprobar que el secreto apunta a la base correcta
        if datos["dbname"] != ambiente:
            raise ValueError(
                "La base del secreto no coincide con el ambiente"
            )

        connection = pymysql.connect(
            host=datos["host"],
            port=int(datos.get("port", 3306)),
            user=datos["username"],
            password=datos["password"],
            db=datos["dbname"],
            connect_timeout=5,
            cursorclass=pymysql.cursors.DictCursor
        )

        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM alumnos;")
            results = cursor.fetchall()

        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps({
                "ambiente": ambiente,
                "base_datos": datos["dbname"],
                "alumnos": results
            }, default=str)
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "headers": headers,
            "body": json.dumps({
                "ambiente": ambiente,
                "error": str(e)
            })
        }

    finally:
        if connection is not None:
            connection.close()