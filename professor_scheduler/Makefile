CC = gcc
CFLAGS = -Wall -Wextra -std=c11 -Iheaders
BUILD = build
PROGRAM = $(BUILD)/scheduler
LIB = $(BUILD)/libschedule.a

OBJECTS = $(BUILD)/model.o $(BUILD)/parser.o $(BUILD)/scheduler.o $(BUILD)/output.o

.PHONY: all clean run import agent

all: $(PROGRAM)

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/model.o: src/model.c headers/model.h | $(BUILD)
	$(CC) $(CFLAGS) -c src/model.c -o $@

$(BUILD)/parser.o: src/parser.c headers/parser.h headers/model.h | $(BUILD)
	$(CC) $(CFLAGS) -c src/parser.c -o $@

$(BUILD)/scheduler.o: src/scheduler.c headers/scheduler.h headers/model.h | $(BUILD)
	$(CC) $(CFLAGS) -c src/scheduler.c -o $@

$(BUILD)/output.o: src/output.c headers/output.h headers/model.h | $(BUILD)
	$(CC) $(CFLAGS) -c src/output.c -o $@

$(LIB): $(OBJECTS)
	ar rcs $@ $(OBJECTS)

$(BUILD)/main.o: src/main.c headers/model.h headers/parser.h headers/output.h headers/scheduler.h | $(BUILD)
	$(CC) $(CFLAGS) -c src/main.c -o $@

$(PROGRAM): $(BUILD)/main.o $(LIB)
	$(CC) $(CFLAGS) $(BUILD)/main.o $(LIB) -o $@

run: $(PROGRAM)
	./$(PROGRAM) data/course_schedule.csv output/course_schedule.csv output/schedule_report.txt

import: run
	python3 database/import_schedule.py output/course_schedule.csv

agent:
	python3 -m uvicorn agent.app:app --host 127.0.0.1 --port 8000 --reload

clean:
	rm -f $(BUILD)/*.o $(LIB) $(PROGRAM)
	rm -f output/course_schedule.csv output/schedule_report.txt
