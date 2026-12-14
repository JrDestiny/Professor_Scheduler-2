#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>
#include "output.h"

static void csv_write_field(FILE *fp, const char *s)
{
    int quote = strpbrk(s, ",\"\n\r") != NULL;
    if (quote) fputc('"', fp);
    for (; *s; s++) {
        if (*s == '"') fputc('"', fp);
        fputc(*s, fp);
    }
    if (quote) fputc('"', fp);
}

static long parse_long_or_zero(const char *s)
{
    char *end = NULL;
    long v;
    if (!s || !*s) return 0;
    v = strtol(s, &end, 10);
    return end == s ? 0 : v;
}

int write_normalized_csv(const char *path, const ScheduleData *data)
{
    FILE *fp = fopen(path, "w");
    if (!fp) return 0;
    fputs("ID,Course Title,CR,Days,Begin,End,Room,Instructor 2025,Enroll,Enroll #\n", fp);
    for (size_t i = 0; i < data->count; i++) {
        const Course *c = &data->courses[i];
        const char *values[] = {c->id,c->course_title,c->credit_hours,c->days,
            c->begin_time,c->end_time,c->room,c->instructor,c->enroll,c->enroll_count};
        for (int j = 0; j < 10; j++) {
            if (j) fputc(',', fp);
            csv_write_field(fp, values[j]);
        }
        fputc('\n', fp);
    }
    fclose(fp);
    return 1;
}

int write_schedule_report(const char *path, const ScheduleData *data)
{
    FILE *fp = fopen(path, "w");
    long total_enrollment = 0;
    size_t incomplete = 0;
    if (!fp) return 0;
    for (size_t i = 0; i < data->count; i++) {
        total_enrollment += parse_long_or_zero(data->courses[i].enroll_count);
        if (!data->courses[i].days[0] || !data->courses[i].begin_time[0] ||
            !data->courses[i].end_time[0]) incomplete++;
    }
    fprintf(fp, "COURSE SCHEDULE REPORT\n");
    fprintf(fp, "======================\n\n");
    fprintf(fp, "Course sections: %zu\n", data->count);
    fprintf(fp, "Total enrollment (sum of Enroll #): %ld\n", total_enrollment);
    fprintf(fp, "Rows missing day/start/end information: %zu\n\n", incomplete);
    fprintf(fp, "COURSE DETAILS\n--------------\n");
    for (size_t i = 0; i < data->count; i++) {
        const Course *c = &data->courses[i];
        fprintf(fp, "%s | %s | %s | %s-%s | Room: %s | Instructor: %s | Enrollment: %s\n",
            c->id, c->course_title, c->days[0] ? c->days : "Not listed",
            c->begin_time[0] ? c->begin_time : "Not listed",
            c->end_time[0] ? c->end_time : "Not listed",
            c->room[0] ? c->room : "Not listed",
            c->instructor[0] ? c->instructor : "Not listed",
            c->enroll_count[0] ? c->enroll_count : "Not listed");
    }
    fclose(fp);
    return 1;
}
