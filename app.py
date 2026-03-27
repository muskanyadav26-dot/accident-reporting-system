from flask import Flask, request, jsonify, send_from_directory, Response
import psycopg2
import math

app = Flask(__name__)

conn = psycopg2.connect(
    database="rti_app",
    user="postgres",
    password="04034514",
    host="localhost",
    port="5432"
)

# serve webpage
@app.route("/")
def home():
    return send_from_directory(".", "index.html")


# distance calculation (meters)
def haversine(lat1, lon1, lat2, lon2):

    R = 6371000

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)

    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    c = 2*math.atan2(math.sqrt(a), math.sqrt(1-a))

    return R*c


# submit report
@app.route("/report", methods=["POST"])
def report():

    try:

        data = request.json

        cursor = conn.cursor()

        cursor.execute("SELECT latitude,longitude,datetime FROM rti")
        rows = cursor.fetchall()

        duplicate = False

        for r in rows:

            dist = haversine(data["latitude"],data["longitude"],r[0],r[1])

            if dist < 50:
                duplicate = True
                break

        status = "duplicate" if duplicate else "valid"

        cursor.execute(
        """
        INSERT INTO rti (name,phone,location,datetime,latitude,longitude)
        VALUES (%s,%s,%s,%s,%s,%s)
        """,
        (
            data["name"],
            data["phone"],
            data["location"],
            data["datetime"],
            data["latitude"],
            data["longitude"]
        )
        )

        conn.commit()
        cursor.close()

        return jsonify({"status":status})

    except Exception as e:

        conn.rollback()

        return jsonify({"error":str(e)})


# load accidents
@app.route("/accidents")
def accidents():

    cursor = conn.cursor()

    cursor.execute(
        "SELECT name,phone,location,datetime,latitude,longitude FROM rti"
    )

    rows = cursor.fetchall()
    cursor.close()

    results=[]

    for r in rows:

        results.append({
            "name":r[0],
            "phone":r[1],
            "location":r[2],
            "datetime":str(r[3]),
            "latitude":r[4],
            "longitude":r[5]
        })

    return jsonify(results)


# dashboard statistics
@app.route("/stats")
def stats():

    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM rti")
    total = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM rti WHERE DATE(datetime)=CURRENT_DATE"
    )
    today = cursor.fetchone()[0]

    cursor.execute(
        "SELECT name,location,datetime FROM rti ORDER BY datetime DESC LIMIT 1"
    )

    last = cursor.fetchone()

    cursor.close()

    latest={}

    if last:
        latest={
            "name":last[0],
            "location":last[1],
            "datetime":str(last[2])
        }

    return jsonify({
        "total_accidents":total,
        "today_accidents":today,
        "latest_report":latest
    })


# filter accidents by date
@app.route("/filter")
def filter_data():

    date=request.args.get("date")

    cursor=conn.cursor()

    cursor.execute(
        "SELECT name,phone,location,datetime,latitude,longitude FROM rti WHERE DATE(datetime)=%s",
        (date,)
    )

    rows=cursor.fetchall()
    cursor.close()

    results=[]

    for r in rows:

        results.append({
            "name":r[0],
            "phone":r[1],
            "location":r[2],
            "datetime":str(r[3]),
            "latitude":r[4],
            "longitude":r[5]
        })

    return jsonify(results)


# export CSV
@app.route("/export")
def export():

    cursor=conn.cursor()

    cursor.execute(
        "SELECT name,phone,location,datetime,latitude,longitude FROM rti"
    )

    rows=cursor.fetchall()
    cursor.close()

    csv="name,phone,location,datetime,latitude,longitude\n"

    for r in rows:
        csv+=",".join([str(i) for i in r])+"\n"

    return Response(
        csv,
        mimetype="text/csv",
        headers={"Content-Disposition":"attachment;filename=accidents.csv"}
    )


if __name__ == "__main__":
    app.run(debug=True)