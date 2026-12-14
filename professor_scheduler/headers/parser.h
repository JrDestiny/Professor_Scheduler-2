#ifndef PARSER_H
#define PARSER_H

#include "model.h"

int parse_schedule_csv(const char *path, ScheduleData *data,
                       char *error_message, size_t error_size);

#endif
