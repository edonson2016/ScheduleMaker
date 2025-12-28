from flask import Flask, render_template, request, redirect, url_for
from calender_service import get_events_for_day
from datetime import datetime
from ProcessSchedule import get_optimal_schedule
import math

def time_to_minutes(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m

app = Flask(__name__)
USER_EVENTS = {}
UNSCHEDULED_EVENTS = []
@app.route("/", methods=["GET", "POST"])
def index():
    global UNSCHEDULED_EVENTS 

    selected_date = (
    request.form.get("date")
    or request.args.get("date")
    or datetime.today().strftime("%Y-%m-%d")
    )

    if request.method == "POST" and request.form.get("action") == "load":
        google_events = get_events_for_day(selected_date)
        for e in google_events:
            e["source"] = "google"
            e["splittable"] = None
            t_start = datetime.fromisoformat(e["start"])
            t_end   = datetime.fromisoformat(e['end'])
            e["duration"] = int(math.ceil((t_end-t_start).total_seconds() / 900)) 
            e["weight"] = 0
            e["deadline"] = None
            #Debug this time calculation because its wrong
            e["start"] = t_start.strftime("%H:%M")
            e["end"]   = t_end.strftime("%H:%M")
            UNSCHEDULED_EVENTS.append(e)

    # Handle new event submission
    if request.method == "POST" and "title" in request.form:
        start_time = request.form.get("start_time") or None
        end_time = request.form.get("end_time") or None
        deadline= request.form.get("deadline") or None
        to_sched = False
        print(request.form.get("to_sched"))
        if request.form.get("to_sched") == "1":
            to_sched = True
        to_generate = False
        if request.form.get("generate") == "1":
            to_generate = True
        splittable = False
        if request.form.get("splittable") == "1":
            splittable = True
        new_event = {
            "title": request.form["title"],
            "start": start_time,
            "end": end_time,
            "to_sched": to_sched,
            "splittable": splittable,
            "deadline": deadline,
            "weight": request.form.get("weight"),
            "duration": request.form.get("duration"),
            "source": "user",
        }

        UNSCHEDULED_EVENTS.append(new_event)

        if to_generate:
            print("Unscheduled: ")
            print(UNSCHEDULED_EVENTS)
            new_schedule_events = get_optimal_schedule(UNSCHEDULED_EVENTS)
            for event in new_schedule_events:
                USER_EVENTS.setdefault(selected_date, []).append(event)
            UNSCHEDULED_EVENTS.clear()

        return redirect(url_for("index", date=selected_date))
    print(f"User events: {USER_EVENTS}")

    events = USER_EVENTS.get(selected_date, [])
    events.sort(key = lambda x: time_to_minutes(x["start"]))
    print(events)

    return render_template(
        "index.html",
        events=events,
        unscheduled_events = UNSCHEDULED_EVENTS,
        selected_date=selected_date
    )


if __name__ == "__main__":
    app.run(debug=True)