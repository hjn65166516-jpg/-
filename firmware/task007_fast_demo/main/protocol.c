#include "protocol.h"

#include <string.h>

#include "cJSON.h"

static bool request_id_is_valid(const char *value)
{
    const size_t len = strlen(value);
    if (len < 1 || len > WQ_REQUEST_ID_MAX_LEN) {
        return false;
    }
    for (size_t i = 0; i < len; ++i) {
        const unsigned char c = (unsigned char)value[i];
        /* Printable ASCII only; reject space, double quote and backslash
         * so a validated id can never break JSONL re-encoding. */
        if (c < 0x21 || c > 0x7E || c == '"' || c == '\\') {
            return false;
        }
    }
    return true;
}

wq_parse_status_t wq_parse_command(const char *line, size_t len,
                                   wq_command_t *out)
{
    out->cmd = WQ_CMD_NONE;
    out->request_id[0] = '\0';

    cJSON *root = cJSON_ParseWithLength(line, len);
    if (root == NULL) {
        return WQ_PARSE_MALFORMED_JSON;
    }

    wq_parse_status_t status = WQ_PARSE_MALFORMED_JSON;

    if (cJSON_IsObject(root) && cJSON_GetArraySize(root) == 1) {
        const cJSON *type =
            cJSON_GetObjectItemCaseSensitive(root, "type");

        if (cJSON_IsString(type) && type->valuestring != NULL &&
            strcmp(type->valuestring, "GET_READY") == 0) {
            out->cmd = WQ_CMD_GET_READY;
            status = WQ_PARSE_OK;
        }
    } else if (cJSON_IsObject(root) && cJSON_GetArraySize(root) == 2) {
        const cJSON *type =
            cJSON_GetObjectItemCaseSensitive(root, "type");
        const cJSON *request_id =
            cJSON_GetObjectItemCaseSensitive(root, "request_id");

        if (cJSON_IsString(type) && cJSON_IsString(request_id) &&
            type->valuestring != NULL && request_id->valuestring != NULL) {
            if (strcmp(type->valuestring, "GET_READY") == 0) {
                /* request_id is an extra member for the one-field command. */
                status = WQ_PARSE_MALFORMED_JSON;
            } else if (strcmp(type->valuestring, "START_FIND_GREEN") != 0) {
                status = WQ_PARSE_UNKNOWN_TYPE;
            } else if (!request_id_is_valid(request_id->valuestring)) {
                status = WQ_PARSE_BAD_REQUEST_ID;
            } else {
                out->cmd = WQ_CMD_START_FIND_GREEN;
                strcpy(out->request_id, request_id->valuestring);
                status = WQ_PARSE_OK;
            }
        }
    }

    cJSON_Delete(root);
    return status;
}

wq_start_decision_t wq_fsm_begin_quest(wq_fsm_state_t *state,
                                       char active_request_id[WQ_REQUEST_ID_MAX_LEN + 1],
                                       const char *request_id)
{
    if (*state == WQ_FSM_QUEST_ACTIVE) {
        if (strcmp(active_request_id, request_id) == 0) {
            return WQ_START_REPLAY;
        }
        return WQ_START_BUSY;
    }
    *state = WQ_FSM_QUEST_ACTIVE;
    strcpy(active_request_id, request_id);
    return WQ_START_ACCEPTED;
}
