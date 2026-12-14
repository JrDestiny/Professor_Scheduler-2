#ifndef OUTPUT_H
#define OUTPUT_H

#include "model.h"

int write_normalized_csv(const char *path, const ScheduleData *data);
int write_schedule_report(const char *path, const ScheduleData *data);

#endif
