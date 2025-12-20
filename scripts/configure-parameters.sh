#!/bin/bash

###############################################################################
# Null Platform Parameter Configuration Script
#
# This script configures parameters in Null Platform (Fabric) by reading
# environment variables from .env file and creating them as app parameters.
#
# Prerequisites:
#   - np CLI installed (npm install -g @nullplatform/cli)
#   - NP_TOKEN exported in environment
#   - .env file with parameters to sync
#   - App NRN (Null Resource Name)
#
# Usage:
#   ./scripts/configure-parameters.sh [--nrn <app-nrn>]
#
# Options:
#   --nrn        Specify the App NRN (required if not in .env)
#
# Get API Key:
#   1. Go to your App Dashboard at https://nullplatform.com
#   2. Click the user profile icon
#   3. Click "Copy personal access token"
#   4. Export it: export NP_TOKEN=<your-token>
#
###############################################################################

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Parse command line arguments
CUSTOM_NRN=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --nrn)
            CUSTOM_NRN="$2"
            shift 2
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo -e "${YELLOW}Usage: $0 [--nrn <app-nrn>]${NC}"
            exit 1
            ;;
    esac
done

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}  Configure Parameters in Fabric Developer Workflow${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Step 1: Check if np CLI is installed
echo -e "${CYAN}[1/6] Checking Null Platform CLI...${NC}"
if ! command -v np &> /dev/null; then
    echo -e "${RED}✗ Error: Null Platform CLI (np) not found${NC}"
    echo -e "${YELLOW}  Install it with: npm install -g @nullplatform/cli${NC}"
    echo -e "${YELLOW}  Or visit: https://docs.nullplatform.com/reference/cli${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Null Platform CLI found${NC}"
echo ""

# Step 2: Check if NP_TOKEN is set
echo -e "${CYAN}[2/6] Checking NP_TOKEN...${NC}"
if [ -z "$NP_TOKEN" ]; then
    echo -e "${RED}✗ Error: NP_TOKEN not found in environment${NC}"
    echo -e "${YELLOW}  Get your API key from Null Platform:${NC}"
    echo -e "${YELLOW}    1. Go to your App Dashboard for your application"
    echo -e "${YELLOW}    2. Click the user profile icon${NC}"
    echo -e "${YELLOW}    3. Click 'Copy personal access token'${NC}"
    echo -e "${YELLOW}    4. Export it: export NP_TOKEN=<your-token>${NC}"
    exit 1
fi
echo -e "${GREEN}✓ NP_TOKEN is set${NC}"
echo ""

# Step 3: Check if .env file exists, create from .env.example if needed
echo -e "${CYAN}[3/6] Checking .env file...${NC}"
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo -e "${YELLOW}⚠ .env file not found${NC}"
        read -p "Would you like to create .env from .env.example? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            cp .env.example .env
            echo -e "${GREEN}✓ Created .env from .env.example${NC}"
            echo -e "${YELLOW}  Please edit .env file and add your actual values, then run this script again${NC}"
            exit 0
        else
            echo -e "${RED}✗ Cannot proceed without .env file${NC}"
            exit 1
        fi
    else
        echo -e "${RED}✗ Error: .env file not found and .env.example doesn't exist${NC}"
        exit 1
    fi
fi
echo -e "${GREEN}✓ .env file found${NC}"
echo ""

# Step 4: Determine NRN to use
echo -e "${CYAN}[4/6] Determining App NRN...${NC}"

# Function to safely extract value from .env file
get_env_value() {
    local key=$1
    local value=""
    
    if [ -f .env ]; then
        # Read line by line, looking for the key
        while IFS= read -r line || [ -n "$line" ]; do
            # Skip comments and empty lines
            [[ "$line" =~ ^#.*$ ]] && continue
            [[ -z "$line" ]] && continue
            [[ ! "$line" =~ = ]] && continue
            
            # Extract key and value
            local line_key=$(echo "$line" | cut -d '=' -f 1)
            if [ "$line_key" = "$key" ]; then
                value=$(echo "$line" | cut -d '=' -f 2- | sed -e "s/^'//" -e "s/'$//" -e 's/^"//' -e 's/"$//')
                break
            fi
        done < .env
    fi
    
    echo "$value"
}

# Load APP_NRN from .env if not provided via command line
if [ -z "$CUSTOM_NRN" ]; then
    APP_NRN=$(get_env_value "APP_NRN")
fi

# Use custom NRN if provided, otherwise use APP_NRN from .env
if [ -n "$CUSTOM_NRN" ]; then
    APP_NRN="$CUSTOM_NRN"
    echo -e "${YELLOW}  Using NRN from command line: ${APP_NRN}${NC}"
elif [ -n "$APP_NRN" ]; then
    echo -e "${GREEN}  Using NRN from .env: ${APP_NRN}${NC}"
else
    echo -e "${RED}✗ Error: APP_NRN not found${NC}"
    echo -e "${YELLOW}  Get your App NRN:${NC}"
    echo -e "${YELLOW}    1. Go to your App Dashboard for your application"
    echo -e "${YELLOW}    2. Click the NRN button to copy your application's NRN${NC}"
    echo -e "${YELLOW}  Then either:${NC}"
    echo -e "${YELLOW}    - Add to .env: APP_NRN=<your-nrn>${NC}"
    echo -e "${YELLOW}    - Or use: make params ARGS=\"--nrn <your-nrn>\"${NC}"
    exit 1
fi
echo ""

# Step 5: Confirm before proceeding
echo -e "${CYAN}[5/6] Ready to configure parameters...${NC}"
echo -e "${YELLOW}  This will create/update parameters in Fabric for:${NC}"
echo -e "${YELLOW}    App NRN: ${APP_NRN}${NC}"
echo ""
read -p "Do you want to proceed? (y/n) " -n 1 -r
echo
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Operation cancelled by user${NC}"
    exit 0
fi

# Step 6: Read .env and create parameters in Null Platform
echo -e "${CYAN}[6/6] Creating parameters in Null Platform...${NC}"
echo ""

CREATED=0
UPDATED=0
SKIPPED=0
FAILED=0

# Secret parameter names (will be marked as secret in Null Platform)
SECRET_PARAMS=(
    "LLM_KEY"
    "EMBEDDING_API_KEY"
    "DB_PASSWORD"
    "PG_PASSWORD"
    "SECURITY_SECRET_KEY"
    "NP_TOKEN"
)

# Function to check if parameter is secret
is_secret_param() {
    local param_name=$1
    for secret in "${SECRET_PARAMS[@]}"; do
        if [ "$param_name" = "$secret" ]; then
            return 0
        fi
    done
    return 1
}

# Read .env file line by line
while IFS= read -r line || [ -n "$line" ]; do
    # Skip comments and empty lines
    [[ "$line" =~ ^#.*$ ]] && continue
    [[ -z "$line" ]] && continue
    
    # Skip lines that don't have = sign
    [[ ! "$line" =~ = ]] && continue
    
    # Extract parameter name and value
    param_name=$(echo "$line" | cut -d '=' -f 1)
    param_value=$(echo "$line" | cut -d '=' -f 2- | sed -e "s/^'//" -e "s/'$//" -e 's/^"//' -e 's/"$//')
    
    # Skip if value is empty or just whitespace
    if [ -z "$param_value" ] || [ "$param_value" = '""' ] || [ "$param_value" = "''" ]; then
        echo -e "${YELLOW}  ⊘ Skipping ${param_name} (empty value)${NC}"
        ((SKIPPED++))
        continue
    fi
    
    # Determine if parameter should be secret
    if is_secret_param "$param_name"; then
        secret_flag="--secret"
        display_value="***REDACTED***"
    else
        secret_flag=""
        display_value="$param_value"
    fi
    
    # Create/update parameter in Null Platform
    echo -e "${BLUE}  Processing: ${param_name}${NC}"
    
    # Escape special characters in value for JSON
    # Replace backslash, double quote, newline, carriage return, tab
    escaped_value=$(echo "$param_value" | sed 's/\\/\\\\/g; s/"/\\"/g; s/$/\\n/g' | tr -d '\n' | sed 's/\\n$//')
    
    # Build JSON body for the request
    # Required fields per Null Platform API:
    # - name: parameter name
    # - nrn: application NRN
    # - type: "environment" or "file"
    # - encoding: "plaintext" or "base64"
    # - secret: true/false
    # - read_only: true/false
    # - variable: environment variable name (required when type is "environment")
    
    if is_secret_param "$param_name"; then
        json_body="{\"name\":\"${param_name}\",\"nrn\":\"${APP_NRN}\",\"type\":\"environment\",\"encoding\":\"plaintext\",\"variable\":\"${param_name}\",\"secret\":true,\"read_only\":false}"
    else
        json_body="{\"name\":\"${param_name}\",\"nrn\":\"${APP_NRN}\",\"type\":\"environment\",\"encoding\":\"plaintext\",\"variable\":\"${param_name}\",\"secret\":false,\"read_only\":false}"
    fi
    
    # Try to create parameter using JSON body
    result=$(np parameter create --body "${json_body}" 2>&1)
    create_exit_code=$?
    
    if [ $create_exit_code -eq 0 ]; then
        # Parameter created successfully, now set its value
        # Extract parameter ID from result (if available in JSON)
        param_id=$(echo "$result" | grep -o '"id":[0-9]*' | head -1 | cut -d':' -f2)
        
        if [ -n "$param_id" ]; then
            # Create value for the parameter
            value_body="{\"value\":\"${escaped_value}\",\"nrn\":\"${APP_NRN}\"}"
            value_result=$(np parameter value create --parameter-id "$param_id" --body "${value_body}" 2>&1)
            
            if [ $? -eq 0 ]; then
                echo -e "${GREEN}    ✓ Created: ${param_name}${NC}"
                echo -e "      Value: ${display_value}"
                ((CREATED++))
            else
                echo -e "${YELLOW}    ⚠ Parameter created but failed to set value: ${param_name}${NC}"
                echo -e "${YELLOW}      Error: ${value_result}${NC}"
                ((CREATED++))
            fi
        else
            echo -e "${GREEN}    ✓ Created: ${param_name}${NC}"
            ((CREATED++))
        fi
    else
        # If creation failed, parameter might already exist - try to find and update its value
        if echo "$result" | grep -q "already exists\|duplicate\|conflict\|unique"; then
            # Parameter exists, try to list and find its ID
            list_result=$(np parameter list --nrn "$APP_NRN" --format json 2>&1)
            
            if [ $? -eq 0 ]; then
                # Try to extract parameter ID for this parameter name
                param_id=$(echo "$list_result" | grep -B5 "\"variable\":\"${param_name}\"" | grep -o '"id":[0-9]*' | head -1 | cut -d':' -f2)
                
                if [ -n "$param_id" ]; then
                    # Update the value
                    value_body="{\"value\":\"${escaped_value}\",\"nrn\":\"${APP_NRN}\"}"
                    value_result=$(np parameter value create --parameter-id "$param_id" --body "${value_body}" 2>&1)
                    
                    if [ $? -eq 0 ]; then
                        echo -e "${GREEN}    ✓ Updated: ${param_name}${NC}"
                        echo -e "      Value: ${display_value}"
                        ((UPDATED++))
                    else
                        echo -e "${RED}    ✗ Failed to update value: ${param_name}${NC}"
                        echo -e "${RED}      Error: ${value_result}${NC}"
                        ((FAILED++))
                    fi
                else
                    echo -e "${YELLOW}    ⚠ Parameter exists but couldn't find ID: ${param_name}${NC}"
                    ((FAILED++))
                fi
            else
                echo -e "${RED}    ✗ Failed to list parameters: ${param_name}${NC}"
                ((FAILED++))
            fi
        else
            echo -e "${RED}    ✗ Failed to create: ${param_name}${NC}"
            echo -e "${RED}      Error: ${result}${NC}"
            ((FAILED++))
        fi
    fi
    
done < .env

echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✓ Configuration complete!${NC}"
echo ""
echo -e "  Created: ${CREATED}"
echo -e "  Updated: ${UPDATED}"
echo -e "  Skipped: ${SKIPPED} (empty values)"

if [ $FAILED -gt 0 ]; then
    echo -e "${RED}  Failed:  ${FAILED}${NC}"
fi

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${CYAN}Next steps:${NC}"
echo -e "  1. Verify parameters in Fabric Developer Workflow App Dashboard"
echo -e "  2. Deploy your application to Fabric"
echo -e "  3. Parameters will be automatically injected at runtime"
echo ""
