#!/bin/bash

set -e

BASE_URL="http://localhost:8000"
REPORT_FILE="test_report.md"
PASSED=0
FAILED=0

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo "# API Endpoint Test Report" > $REPORT_FILE
echo "Generated: $(date)" >> $REPORT_FILE
echo "" >> $REPORT_FILE

log_test() {
    local test_name=$1
    local status=$2
    local response=$3
    local http_code=$4

    if [ "$status" == "PASS" ]; then
        echo -e "${GREEN}✓ PASS${NC}: $test_name (HTTP $http_code)"
        echo "- ✅ **PASS**: $test_name (HTTP $http_code)" >> $REPORT_FILE
        ((PASSED++))
    else
        echo -e "${RED}✗ FAIL${NC}: $test_name (HTTP $http_code)"
        echo "- ❌ **FAIL**: $test_name (HTTP $http_code)" >> $REPORT_FILE
        echo "  \`\`\`" >> $REPORT_FILE
        echo "  $response" >> $REPORT_FILE
        echo "  \`\`\`" >> $REPORT_FILE
        ((FAILED++))
    fi
}

test_endpoint() {
    local method=$1
    local endpoint=$2
    local data=$3
    local token=$4
    local expected_code=$5
    local test_name=$6

    local auth_header=""
    if [ ! -z "$token" ]; then
        auth_header="Authorization: Bearer $token"
    fi

    if [ "$method" == "GET" ]; then
        response=$(curl -s -w "\n%{http_code}" -X GET "$BASE_URL$endpoint" \
            -H "Content-Type: application/json" \
            ${token:+-H "$auth_header"})
    elif [ "$method" == "POST" ]; then
        response=$(curl -s -w "\n%{http_code}" -X POST "$BASE_URL$endpoint" \
            -H "Content-Type: application/json" \
            ${token:+-H "$auth_header"} \
            -d "$data")
    elif [ "$method" == "PUT" ]; then
        response=$(curl -s -w "\n%{http_code}" -X PUT "$BASE_URL$endpoint" \
            -H "Content-Type: application/json" \
            ${token:+-H "$auth_header"} \
            -d "$data")
    elif [ "$method" == "DELETE" ]; then
        response=$(curl -s -w "\n%{http_code}" -X DELETE "$BASE_URL$endpoint" \
            -H "Content-Type: application/json" \
            ${token:+-H "$auth_header"} \
            ${data:+-d "$data"})
    fi

    http_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')

    if [ "$http_code" == "$expected_code" ]; then
        log_test "$test_name" "PASS" "$body" "$http_code"
    else
        log_test "$test_name" "FAIL" "$body" "$http_code"
    fi

    echo "$body"
}

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   API ENDPOINT AUTOMATED TESTING${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

echo "## Health Check" >> $REPORT_FILE
echo -e "${YELLOW}Testing: Health Check${NC}"
test_endpoint "GET" "/health" "" "" "200" "Health Check"
echo ""

TEST_EMAIL="test_$(date +%s)@example.com"
TEST_PHONE="+628123456$(date +%s | tail -c 4)"
TEST_PASSWORD="SecurePassword123!"
USER_ID=""
SESSION_ID=""
ACCESS_TOKEN=""

echo "## 1. Authentication Flow" >> $REPORT_FILE
echo -e "${YELLOW}=== 1. AUTHENTICATION FLOW ===${NC}"

echo -e "${BLUE}Step 1: User Registration${NC}"
register_response=$(test_endpoint "POST" "/auth/register" \
    "{\"username\":\"testuser\",\"email\":\"$TEST_EMAIL\",\"phone\":\"$TEST_PHONE\",\"password\":\"$TEST_PASSWORD\",\"company\":\"TestCo\",\"region\":\"US\"}" \
    "" "200" "POST /auth/register")

USER_ID=$(echo "$register_response" | jq -r '.user_id // empty')
SESSION_ID=$(echo "$register_response" | jq -r '.session_id // empty')
echo "User ID: $USER_ID"
echo "Session ID: $SESSION_ID"
echo ""

if [ ! -z "$SESSION_ID" ]; then
    echo -e "${BLUE}Step 2: Verify Registration with OTP${NC}"
    echo -e "${YELLOW}Note: Using hardcoded OTP '123456' (development mode)${NC}"
    test_endpoint "POST" "/auth/verify-registration" \
        "{\"user_id\":\"$USER_ID\",\"session_id\":\"$SESSION_ID\",\"otp_code\":\"123456\"}" \
        "" "200" "POST /auth/verify-registration"
    echo ""
fi

echo -e "${BLUE}Step 3: Login${NC}"
login_response=$(test_endpoint "POST" "/auth/login" \
    "{\"email\":\"$TEST_EMAIL\",\"password\":\"$TEST_PASSWORD\"}" \
    "" "200" "POST /auth/login")

LOGIN_SESSION_ID=$(echo "$login_response" | jq -r '.session_id // empty')
echo "Login Session ID: $LOGIN_SESSION_ID"
echo ""

if [ ! -z "$LOGIN_SESSION_ID" ]; then
    echo -e "${BLUE}Step 4: Verify Login OTP${NC}"
    echo -e "${YELLOW}Note: Using hardcoded OTP '123456' (development mode)${NC}"
    verify_login_response=$(test_endpoint "POST" "/auth/login/verify" \
        "{\"session_id\":\"$LOGIN_SESSION_ID\",\"otp_code\":\"123456\"}" \
        "" "200" "POST /auth/login/verify")

    ACCESS_TOKEN=$(echo "$verify_login_response" | jq -r '.access_token // empty')
    echo "Access Token: ${ACCESS_TOKEN:0:50}..."
    echo ""
fi

if [ -z "$ACCESS_TOKEN" ]; then
    echo -e "${RED}FATAL: Could not obtain access token. Stopping tests.${NC}"
    exit 1
fi

echo "## 2. User Profile Management" >> $REPORT_FILE
echo -e "${YELLOW}=== 2. USER PROFILE MANAGEMENT ===${NC}"

echo -e "${BLUE}Test: Get Profile${NC}"
test_endpoint "GET" "/profile/me" "" "$ACCESS_TOKEN" "200" "GET /profile/me"
echo ""

echo -e "${BLUE}Test: Update Profile Info${NC}"
test_endpoint "PUT" "/profile/info" \
    "{\"username\":\"updateduser\",\"company\":\"NewCompany\",\"region\":\"EU\"}" \
    "$ACCESS_TOKEN" "200" "PUT /profile/info"
echo ""

echo -e "${BLUE}Test: Change Password${NC}"
test_endpoint "PUT" "/profile/password" \
    "{\"old_password\":\"$TEST_PASSWORD\",\"new_password\":\"NewSecurePass456!\"}" \
    "$ACCESS_TOKEN" "200" "PUT /profile/password"
echo ""

NEW_EMAIL="newemail_$(date +%s)@example.com"
echo -e "${BLUE}Test: Initiate Email Update${NC}"
email_update_response=$(test_endpoint "POST" "/profile/email/update" \
    "{\"new_email\":\"$NEW_EMAIL\"}" \
    "$ACCESS_TOKEN" "200" "POST /profile/email/update")

EMAIL_SESSION_ID=$(echo "$email_update_response" | jq -r '.session_id // empty')
echo ""

if [ ! -z "$EMAIL_SESSION_ID" ]; then
    echo -e "${BLUE}Test: Verify Email Update${NC}"
    test_endpoint "POST" "/profile/email/verify" \
        "{\"session_id\":\"$EMAIL_SESSION_ID\",\"otp_code\":\"123456\"}" \
        "$ACCESS_TOKEN" "200" "POST /profile/email/verify"
    echo ""
fi

NEW_PHONE="+628999$(date +%s | tail -c 7)"
echo -e "${BLUE}Test: Initiate Phone Update${NC}"
phone_update_response=$(test_endpoint "POST" "/profile/phone/update" \
    "{\"new_phone\":\"$NEW_PHONE\"}" \
    "$ACCESS_TOKEN" "200" "POST /profile/phone/update")
echo ""

echo "## 3. Session Management" >> $REPORT_FILE
echo -e "${YELLOW}=== 3. SESSION MANAGEMENT ===${NC}"

echo -e "${BLUE}Test: List Active Sessions${NC}"
test_endpoint "GET" "/auth/sessions?active_only=true" "" "$ACCESS_TOKEN" "200" "GET /auth/sessions"
echo ""

echo -e "${BLUE}Test: List All Sessions (including history)${NC}"
test_endpoint "GET" "/auth/sessions?active_only=false" "" "$ACCESS_TOKEN" "200" "GET /auth/sessions (all)"
echo ""

if [ ! -z "$LOGIN_SESSION_ID" ]; then
    echo -e "${BLUE}Test: Get Session Detail${NC}"
    test_endpoint "GET" "/auth/sessions/$LOGIN_SESSION_ID" "" "$ACCESS_TOKEN" "200" "GET /auth/sessions/{id}"
    echo ""
fi

echo -e "${BLUE}Test: Get Session History${NC}"
test_endpoint "GET" "/auth/sessions/history?limit=10&offset=0" "" "$ACCESS_TOKEN" "200" "GET /auth/sessions/history"
echo ""

echo -e "${BLUE}Test: Get Session Analytics${NC}"
test_endpoint "GET" "/auth/sessions/analytics" "" "$ACCESS_TOKEN" "200" "GET /auth/sessions/analytics"
echo ""

echo -e "${BLUE}Test: Revoke All Other Sessions${NC}"
test_endpoint "POST" "/auth/sessions/revoke-all-others" "{}" "$ACCESS_TOKEN" "200" "POST /auth/sessions/revoke-all-others"
echo ""

echo "## 4. Logout" >> $REPORT_FILE
echo -e "${YELLOW}=== 4. LOGOUT ===${NC}"

echo -e "${BLUE}Test: Logout${NC}"
test_endpoint "POST" "/auth/logout" "" "$ACCESS_TOKEN" "200" "POST /auth/logout"
echo ""

echo "## Test Summary" >> $REPORT_FILE
echo "" >> $REPORT_FILE
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}          TEST SUMMARY${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}Passed: $PASSED${NC}"
echo -e "${RED}Failed: $FAILED${NC}"
echo -e "Total: $((PASSED + FAILED))"
echo ""

echo "**Total Tests**: $((PASSED + FAILED))" >> $REPORT_FILE
echo "**Passed**: ✅ $PASSED" >> $REPORT_FILE
echo "**Failed**: ❌ $FAILED" >> $REPORT_FILE
echo "" >> $REPORT_FILE

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}All tests passed! 🎉${NC}"
    echo "**Status**: ✅ ALL TESTS PASSED 🎉" >> $REPORT_FILE
else
    echo -e "${YELLOW}Some tests failed. See report above.${NC}"
    echo "**Status**: ⚠️ SOME TESTS FAILED" >> $REPORT_FILE
fi

echo ""
echo -e "${BLUE}Report saved to: $REPORT_FILE${NC}"
