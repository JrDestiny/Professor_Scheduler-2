#include <stdio.h>
#include "model.h"
#include "parser.h"
#include "output.h"
#include "scheduler.h"

int main(int argc, char **argv)
{
    const char *input = argc > 1 ? argv[1] : "data/course_schedule.csv";
    const char *normalized = argc > 2 ? argv[2] : "output/course_schedule.csv";
    const char *report = argc > 3 ? argv[3] : "output/schedule_report.txt";
    ScheduleData data;
    char error[512] = {0};

    if (argc > 4) {
        fprintf(stderr, "Usage: %s [input.csv] [normalized_output.csv] [report.txt]\n", argv[0]);
        return 2;
    }
    initialize_schedule(&data);
    if (!parse_schedule_csv(input, &data, error, sizeof(error))) {
        fprintf(stderr, "ERROR: %s\n", error);
        free_schedule(&data);
        return 1;
    }
    if (!write_normalized_csv(normalized, &data)) {
        fprintf(stderr, "ERROR: Could not write %s\n", normalized);
        free_schedule(&data);
        return 1;
    }
    if (!write_schedule_report(report, &data)) {
        fprintf(stderr, "ERROR: Could not write %s\n", report);
        free_schedule(&data);
        return 1;
    }
    print_schedule_summary(&data);
    printf("Normalized CSV: %s\nReport: %s\n", normalized, report);
    free_schedule(&data);
    return 0;
}
