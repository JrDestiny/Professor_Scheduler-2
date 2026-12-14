#include <stdlib.h>
#include "model.h"

void initialize_schedule(ScheduleData *data)
{
    data->courses = NULL;
    data->count = 0;
    data->capacity = 0;
}

void free_schedule(ScheduleData *data)
{
    free(data->courses);
    data->courses = NULL;
    data->count = 0;
    data->capacity = 0;
}

int append_course(ScheduleData *data, const Course *course)
{
    if (data->count == data->capacity) {
        size_t new_capacity = data->capacity == 0 ? 16 : data->capacity * 2;
        Course *new_courses = realloc(data->courses, new_capacity * sizeof(Course));
        if (new_courses == NULL) return 0;
        data->courses = new_courses;
        data->capacity = new_capacity;
    }
    data->courses[data->count++] = *course;
    return 1;
}
