set Events;
set Deadline_Events within Events;
set No_Split_Events within Events;
set Time_Block ordered circular;

var start{e in Events, t in Time_Block} binary;
var enroll{e in Events, t in Time_Block} >= 0 binary;
var time_left{e in Events} >= 0 integer;
var deadline_missed{e in Deadline_Events} >= 0 binary;

param time_pref{e in Events, t in Time_Block} >= 0 integer default 0;
param duration{e in Events} >= 0 integer;
param weight{e in Events} >= 0 integer;
param deadline{e in Deadline_Events} >= 0 integer; 

param M >= 0 integer; 
param deadline_penalty >= 0 integer;
param late_penalty >= 0 integer;
param chunk_penalty >= 0 integer;

minimize Events_Left:
	sum{e in Events} time_left[e]*weight[e] +
	sum{e in Deadline_Events} time_left[e]*weight[e]*deadline_penalty +
	sum{e in Deadline_Events} deadline_missed[e]*late_penalty +
	sum{e in Events, t in Time_Block} start[e, t] -
	sum{e in Events, t in Time_Block} enroll[e,t]*time_pref[e,t];

subject to No_Conflict{t in Time_Block}:
	sum{e in Events} enroll[e,t] = 1;

subject to Duration{e in Events}:
	sum{t in Time_Block} enroll[e,t] = duration[e] - time_left[e];
	
subject to Missed_Deadline{e in Deadline_Events, t in Time_Block: ord(t) >= deadline[e]}:
	deadline_missed[e] >= enroll[e,t];
	
subject to Missed_Deadline_Time_Remain{e in Deadline_Events}:
	deadline_missed[e] * M >= time_left[e];
	
subject to Start_Times{e in Events, t in Time_Block}:
	start[e,t] <= 1 - enroll[e, prev(t)];

subject to Enroll_When_Start{e in Events, t in Time_Block}:
	start[e,t] >= enroll[e,t] - enroll[e, prev(t)];

subject to No_Split{e in No_Split_Events}:
    sum{t in Time_Block} start[e,t] = 1;

subject to No_Split_Finished{e in No_Split_Events}:
	time_left[e] = 0;