#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include "parser.h"

#define MAX_COLUMNS 32

static void trim(char *s)
{
    size_t len;
    char *start = s;
    while (*start && isspace((unsigned char)*start)) start++;
    if (start != s) memmove(s, start, strlen(start) + 1);
    len = strlen(s);
    while (len > 0 && isspace((unsigned char)s[len - 1])) s[--len] = '\0';
}

static void normalize_header(const char *src, char *dst, size_t n)
{
    size_t j = 0;
    while (*src && j + 1 < n) {
        unsigned char c = (unsigned char)*src++;
        if (!isspace(c) && c != '_' && c != '-') dst[j++] = (char)tolower(c);
    }
    dst[j] = '\0';
}

/* CSV field parser: supports quoted fields, commas inside quotes and doubled quotes. */
static int split_csv_line(const char *line, char fields[][FIELD_LEN], int max_fields)
{
    int count = 0;
    size_t j = 0;
    int quoted = 0;
    const char *p = line;

    if (max_fields <= 0) return -1;
    memset(fields, 0, (size_t)max_fields * FIELD_LEN);

    while (1) {
        char c = *p++;
        if (quoted) {
            if (c == '"') {
                if (*p == '"') { if (j + 1 < FIELD_LEN) fields[count][j++] = '"'; p++; }
                else quoted = 0;
            } else if (c == '\0') {
                return -1;
            } else if (j + 1 < FIELD_LEN) fields[count][j++] = c;
        } else {
            if (c == '"') {
                if (j == 0) quoted = 1;
                else if (j + 1 < FIELD_LEN) fields[count][j++] = c;
            } else if (c == ',' || c == '\0') {
                fields[count][j] = '\0';
                trim(fields[count]);
                count++;
                if (c == '\0') break;
                if (count >= max_fields) return -1;
                j = 0;
            } else if (j + 1 < FIELD_LEN) {
                fields[count][j++] = c;
            }
        }
    }
    return count;
}

static int find_column(char headers[][FIELD_LEN], int count, const char *wanted)
{
    char target[FIELD_LEN], current[FIELD_LEN];
    normalize_header(wanted, target, sizeof(target));
    for (int i = 0; i < count; i++) {
        normalize_header(headers[i], current, sizeof(current));
        if (strcmp(target, current) == 0) return i;
    }
    return -1;
}

int parse_schedule_csv(const char *path, ScheduleData *data,
                       char *error_message, size_t error_size)
{
    FILE *fp = fopen(path, "r");
    char *line = NULL;
    size_t linecap = 0;
    ssize_t linelen;
    char headers[MAX_COLUMNS][FIELD_LEN];
    int header_count, idx[10];
    size_t line_number = 0;

    if (!fp) {
        snprintf(error_message, error_size, "Cannot open input file: %s", path);
        return 0;
    }
    linelen = getline(&line, &linecap, fp);
    line_number++;
    if (linelen < 0) {
        snprintf(error_message, error_size, "The input CSV is empty.");
        fclose(fp); free(line); return 0;
    }
    while (linelen > 0 && (line[linelen-1] == '\n' || line[linelen-1] == '\r'))
        line[--linelen] = '\0';
    if ((unsigned char)line[0] == 0xEF && (unsigned char)line[1] == 0xBB &&
        (unsigned char)line[2] == 0xBF) memmove(line, line + 3, strlen(line + 3) + 1);

    header_count = split_csv_line(line, headers, MAX_COLUMNS);
    if (header_count < 0) {
        snprintf(error_message, error_size, "Could not parse the CSV header.");
        fclose(fp); free(line); return 0;
    }

    const char *required[10] = {
        "ID", "Course Title", "CR", "Days", "Begin", "End", "Room",
        "Instructor 2025", "Enroll", "Enroll #"
    };
    for (int i = 0; i < 10; i++) {
        idx[i] = find_column(headers, header_count, required[i]);
        if (idx[i] < 0) {
            snprintf(error_message, error_size, "Missing required CSV column: %s", required[i]);
            fclose(fp); free(line); return 0;
        }
    }

    while ((linelen = getline(&line, &linecap, fp)) >= 0) {
        char fields[MAX_COLUMNS][FIELD_LEN];
        Course c = {0};
        int field_count;
        line_number++;
        while (linelen > 0 && (line[linelen-1] == '\n' || line[linelen-1] == '\r'))
            line[--linelen] = '\0';
        if (linelen == 0) continue;
        field_count = split_csv_line(line, fields, MAX_COLUMNS);
        if (field_count < 0) {
            snprintf(error_message, error_size, "Malformed CSV row at line %zu.", line_number);
            fclose(fp); free(line); return 0;
        }
        #define COPY_FIELD(dest, col) do { \
            if (idx[col] < field_count) snprintf((dest), sizeof(dest), "%s", fields[idx[col]]); \
        } while (0)
        COPY_FIELD(c.id, 0);
        COPY_FIELD(c.course_title, 1);
        COPY_FIELD(c.credit_hours, 2);
        COPY_FIELD(c.days, 3);
        COPY_FIELD(c.begin_time, 4);
        COPY_FIELD(c.end_time, 5);
        COPY_FIELD(c.room, 6);
        COPY_FIELD(c.instructor, 7);
        COPY_FIELD(c.enroll, 8);
        COPY_FIELD(c.enroll_count, 9);
        #undef COPY_FIELD
        if (c.id[0] == '\0') continue;
        if (!append_course(data, &c)) {
            snprintf(error_message, error_size, "Out of memory while reading CSV.");
            fclose(fp); free(line); return 0;
        }
    }
    fclose(fp);
    free(line);
    if (data->count == 0) {
        snprintf(error_message, error_size, "No course records were found in the CSV.");
        return 0;
    }
    return 1;
}
