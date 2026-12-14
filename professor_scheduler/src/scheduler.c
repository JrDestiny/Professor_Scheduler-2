#include <stdio.h>
#include "scheduler.h"

void print_schedule_summary(const ScheduleData *data)
{
    printf("Loaded %zu course sections.\n", data->count);
    printf("The detailed normalized schedule and text report are in the output/ directory.\n");
}
