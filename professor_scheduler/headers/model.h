#ifndef MODEL_H
#define MODEL_H

#include <stddef.h>

#define FIELD_LEN 512

typedef struct {
    char id[FIELD_LEN];
    char course_title[FIELD_LEN];
    char credit_hours[FIELD_LEN];
    char days[FIELD_LEN];
    char begin_time[FIELD_LEN];
    char end_time[FIELD_LEN];
    char room[FIELD_LEN];
    char instructor[FIELD_LEN];
    char enroll[FIELD_LEN];
    char enroll_count[FIELD_LEN];
} Course;

typedef struct {
    Course *courses;
    size_t count;
    size_t capacity;
} ScheduleData;

void initialize_schedule(ScheduleData *data);
void free_schedule(ScheduleData *data);
int append_course(ScheduleData *data, const Course *course);

#endif
