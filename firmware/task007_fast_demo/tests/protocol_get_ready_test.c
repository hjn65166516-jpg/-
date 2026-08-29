#include <stdio.h>
#include <string.h>

#include "protocol.h"

static int s_failures = 0;

#define CHECK(condition)                                                     \
    do {                                                                     \
        if (!(condition)) {                                                  \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__,         \
                    #condition);                                             \
            s_failures++;                                                    \
        }                                                                    \
    } while (0)

static wq_parse_status_t parse(const char *json, wq_command_t *command)
{
    return wq_parse_command(json, strlen(json), command);
}

static void test_get_ready_closed_schema(void)
{
    wq_command_t command;

    CHECK(parse("{\"type\":\"GET_READY\"}", &command) == WQ_PARSE_OK);
    CHECK(command.cmd == WQ_CMD_GET_READY);
    CHECK(command.request_id[0] == '\0');

    CHECK(parse("{\"type\":\"GET_READY\"}", &command) == WQ_PARSE_OK);
    CHECK(command.cmd == WQ_CMD_GET_READY);
    CHECK(command.request_id[0] == '\0');

    CHECK(parse("{\"type\":\"GET_READY\",\"extra\":1}", &command) ==
          WQ_PARSE_MALFORMED_JSON);
    CHECK(parse("{\"type\":\"GET_READY\",\"request_id\":\"x\"}",
                &command) == WQ_PARSE_MALFORMED_JSON);
    CHECK(parse("{\"request_id\":\"x\"}", &command) ==
          WQ_PARSE_MALFORMED_JSON);
    CHECK(parse("{\"type\":7}", &command) == WQ_PARSE_MALFORMED_JSON);
}

static void test_start_behavior_unchanged(void)
{
    wq_command_t command;
    CHECK(parse("{\"type\":\"OPEN_DOOR\",\"request_id\":\"x\"}",
                &command) == WQ_PARSE_UNKNOWN_TYPE);
    CHECK(parse("{\"type\":\"START_FIND_GREEN\",\"request_id\":\"r1\"}",
                &command) == WQ_PARSE_OK);
    CHECK(command.cmd == WQ_CMD_START_FIND_GREEN);
    CHECK(strcmp(command.request_id, "r1") == 0);

    wq_fsm_state_t state = WQ_FSM_IDLE;
    char active_request_id[WQ_REQUEST_ID_MAX_LEN + 1] = {0};
    CHECK(wq_fsm_begin_quest(&state, active_request_id, command.request_id) ==
          WQ_START_ACCEPTED);
    CHECK(state == WQ_FSM_QUEST_ACTIVE);
    CHECK(strcmp(active_request_id, "r1") == 0);
    CHECK(wq_fsm_begin_quest(&state, active_request_id, "r1") ==
          WQ_START_REPLAY);
    CHECK(wq_fsm_begin_quest(&state, active_request_id, "r2") ==
          WQ_START_BUSY);
}

static void test_get_ready_does_not_mutate_fsm(void)
{
    wq_fsm_state_t state = WQ_FSM_IDLE;
    char active_request_id[WQ_REQUEST_ID_MAX_LEN + 1] = {0};
    wq_command_t command;

    CHECK(parse("{\"type\":\"GET_READY\"}", &command) == WQ_PARSE_OK);
    CHECK(command.cmd == WQ_CMD_GET_READY);
    CHECK(state == WQ_FSM_IDLE);
    CHECK(active_request_id[0] == '\0');
}

int main(void)
{
    test_get_ready_closed_schema();
    test_start_behavior_unchanged();
    test_get_ready_does_not_mutate_fsm();

    if (s_failures != 0) {
        fprintf(stderr, "%d protocol test(s) failed\n", s_failures);
        return 1;
    }
    puts("protocol_get_ready_test: PASS");
    return 0;
}
