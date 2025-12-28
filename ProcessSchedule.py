from amplpy import AMPL
import pandas as pd
from collections import defaultdict

""" 
Dataframe:
Key = Events
Values:
Splittable = bool
Deadline = int / Null
Starttime = int / Null
duration = int
time_pref = list of ints
weight = int
"""
test = [{'title': 'aa', 'start': None, 'end': None, 'to_sched': True, 'splittable': True, 'deadline': '15:50', 'weight': '1', 'duration': '1', 'source': 'user'}]
def time_to_int(time):
    print(f'Time: {time}')
    hour, minute = map(int, time.split(":"))
    return min(max(32, (hour*4 + (minute // 15))), 80) - 32

def int_to_time(i):
    print(f"Int: {i}")
    hour = (i + 32) // 4
    minute = ((i + 32) % 4) * 15
    if minute == 0: 
        minute = "00"
    return str(hour) + ":" + str(minute)

def get_event_params(events_list):
    # Implement with FrontEnd


    Events = {}
    for event in events_list:
        Events[event["title"]] = [event["splittable"], 
                                  time_to_int(event["deadline"]) if event["deadline"] is not None else -1,
                                  time_to_int(event["start"]) if event["start"] is not None else -1,
                                  int(event["duration"]),
                                  [],
                                  int(event["weight"])]
    return Events



def get_optimal_schedule(Events):

    event_format = get_event_params(Events)
    # Add freetime
    event_format["FreeTime"] = [True, -1, -1, 10000000, [], 0]

    ampl = AMPL()
    ampl.read("MakeSchedule.mod")
    event_df = pd.DataFrame.from_dict(event_format, orient="index", columns=["Splittable", "Deadline", "StartTime", "Duration","TimePref", "Weight"])
    
    # Sets
    ampl.get_set("Events").set_values(event_df.index.tolist())
    ampl.get_set("Time_Block").set_values([i for i in range(1,49)])
    nosplit_events = event_df[event_df["Splittable"].apply(lambda x: not x)].index.to_list()
    ampl.get_set("No_Split_Events").set_values(nosplit_events)
    deadline_events = event_df[event_df["Deadline"].apply(lambda x: x > 0)].index.to_list()
    ampl.get_set("Deadline_Events").set_values(deadline_events)

    # Params
    time_pref_df = {}
    deadline_df = {}
    for event_row in event_df.iterrows():
        #print(event_row["TimePref"])
        for time in event_row[1]["TimePref"]:
            time_pref_df[(event_row[0], time)] = 1

        if event_row[1]["Deadline"] > 0:
            deadline_df[event_row[0]] = event_row[1]["Deadline"]

    ampl.get_parameter("time_pref").set_values(time_pref_df)
    ampl.get_parameter("duration").set_values(event_df["Duration"])
    ampl.get_parameter("weight").set_values(event_df["Weight"])
    ampl.get_parameter("deadline").set_values(deadline_df)

    # Fix StartTimes:
    Start = ampl.get_variable("start")
    for event_row in event_df.iterrows():
        if event_row[1]["StartTime"] > 0:
            Start[event_row[0], event_row[1]["StartTime"]].fix(1)

    # Default Params
    ampl.get_parameter("deadline_penalty").set(5)
    ampl.get_parameter("late_penalty").set(5)
    ampl.get_parameter("chunk_penalty").set(3)
    ampl.get_parameter("M").set(1000000000)

    # Set Solver:
    ampl.option["solver"] = "highs"
    # Solve
    print("solver starting...")
    ampl.solve()
    df = ampl.get_variable("enroll").get_values().to_pandas()
    # Print them
    final_event_list = defaultdict(list)
    past_event = ""
    past_value = 0
    event_list = 0
    for item in df.iterrows():
        if past_event != item[0][0]:
            event_list = 0
        if item[1]["enroll.val"] == 1:
            final_event_list[item[0][0] + " " + str(event_list)].append(item[0][1])
        if past_value == 1 and item[1]["enroll.val"] == 0:
            event_list += 1
        past_value = item[1]["enroll.val"]
        past_event = item[0][0]
    
    event_list = []
    for key in final_event_list.keys():
        event_list.append({
            "title": key,
            "start": int_to_time(min(final_event_list[key])),
            "end": int_to_time(1+max(final_event_list[key]))
        })
    print(event_list)
    return event_list