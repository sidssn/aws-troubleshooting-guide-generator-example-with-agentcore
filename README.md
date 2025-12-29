# Strands Troubleshooting Guide Generator for AWS - Bedrock AgentCore

A simple Bedrock AgentCore agent built with Strands that generates troubleshooting guides for aws.

## Project Setup

### Prerequisites
- Python 3.13+
- Poetry (Python dependency manager)
- AWS credentials configured with appropriate Bedrock permissions

### Local Development Setup

This project uses Poetry to manage dependencies and create an isolated virtual environment.

#### Initial Setup (Already Done)
```bash
# Initialize Poetry project
poetry init

# Configure Poetry to create venv in local directory
poetry config virtualenvs.in-project true
```

#### Running the Project

1. **Activate the Poetry environment:**
```bash
poetry shell
```

2. **Verify the virtual environment is activated:**
```bash
poetry env list
```

You should see your environment marked as active (with an asterisk).

3. **Install dependencies:**
```bash
poetry install
```

4. **Test the agent locally:**
```bash
python main.py
```

5. **Export poetry toml to requirements for runtime build:**
```bash
poetry export --without-hashes --format=requirements.txt > requirements.txt
```

## AgentCore Setup and Deployment

### Prerequisites
- AWS CLI configured with your profile
- AWS credentials with Bedrock and ECR permissions

### Configure AWS Profile

Set your AWS profile before running AgentCore commands:
```bash
export AWS_PROFILE=your-profile-name
export AWS_REGION=your-region (currently Agentcore Obs is only in us-east-1 so using that)
```

### Generate Dockerfile with AgentCore

The AgentCore CLI automatically generates a production-ready Dockerfile and deployment configuration:

```bash
agentcore configure --name strands_aws_troubleshoot_guide_gen -e main.py
```

This command expects inputs and does below tasks:
- Analyzes your agent code
- Generates a Dockerfile optimized for AgentCore Runtime
- Creates configuration files for deployment
- Sets up IAM roles and permissions

If you already have infrastructure set up, you can use the below and provide existing resources:

```bash
agentcore configure --entrypoint main.py --name strands_aws_troubleshoot_guide_gen --execution-role <existing_bedrock_agentcore_role_name> --ecr <existing_ecr_repo_arn> --requirements-file requirements.txt --disable-memory --region us-east-1 -ni
```

### Test Locally Before Deployment

You can test your agent locally using AgentCore's development server:

```bash
python main.py
```

### Testing with curl locally

See `prompts/prompt.md` for the agent's system prompt and expected input format.

## Output
The agent generates a complete static website based on the provided topic and site name, structured with HTML, CSS, and JavaScript files. The output is zipped and uploaded to the specified S3 bucket, with a presigned URL returned for download. For example, a sample output might look like this:

```
{"message": "Perfect! I have successfully generated a comprehensive AWS troubleshooting guide for the SQS Dead Letter Queue message accumulation issue. Here's what has been created:\n\n## Generated Files:\n\n1. **overview.md** - Executive summary of the problem, impact assessment, and scope\n2. **symptoms.md** - Observable signals, error patterns, and visibility indicators\n3. **quick-triage.md** - 5-10 minute diagnostic checklist with decision table\n4. **decision-tree.html** - Interactive Mermaid flowchart for systematic troubleshooting\n5. **aws-specific-checks.md** - Deep dive into SQS configuration, IAM, FIFO queues, Lambda integration with Terraform code examples\n6. **cli-commands.sh** - Copy/paste ready AWS CLI commands for diagnostics (7 sections of commands)\n7. **metrics-and-logs.md** - CloudWatch metrics, alarms, log analysis queries, and dashboard setup with Terraform\n8. **common-root-causes.md** - 9 root causes with symptoms, verification steps, quick fixes, and prevention (25% consumer not running, 20% IAM issues, 18% malformed data, etc.)\n9. **escalation.md** - 4-level escalation matrix with templates, communication examples, and handoff procedures\n10. **prevention.md** - Long-term fixes including P0 (monitoring alarms), P1 (IaC validation, archival), P2 (load testing, logging), and implementation checklist\n\nAll files are production-ready, contain only substantive content, use AWS best practices, and are written for experienced on-call engineers."}
```

You can download the zip file from the provided `zip_url`.

## Deployment to AWS

### Deploy to AgentCore Runtime

```bash
agentcore deploy
```

This command:
- Builds and pushes the Docker image to ECR using CodeBuild
- Creates the AgentCore Runtime
- Provisions memory and gateway resources if needed and configured
- Configures observability and logging, please ensure you have enabled the `Enable Transaction Search` in AWS Cloudwatch to receive traces which help see the flow of assessment for your agent.

### Check Deployment Status

```bash
agentcore status
```

## Invoking the Deployed Agent

Once deployed, invoke your agent using AgentCore CLI:

```bash
 agentcore invoke '{
  "service": "API Gateway",
  "issue": "Intermittent 5xx errors and increased latency on production API",                                                                                                                                             "severity": "2",
  "output_dir": "apigw-lambda-5xx-troubleshooting",
  "s3_bucket": "bucket-name"
  }'
```

## Agent Capabilities

The AWS Troubleshooting Guide Agent generates complete, structured guides with:

- **Markdown Runbooks**: Clear, high-yield explanations for each AWS service issue
- **Decision Trees**: Visual if/then logic for problem-solving (`.mmd` and `.png` output)
- **CLI & Automation Snippets**: Ready-to-use commands for Lambda, DynamoDB, S3, API Gateway, and SSM
- **Severity-Based Escalation**: Guidance on when to involve AWS Support or a TAM considering RPO/RTO targets
- **Metrics & Logs Checks**: Step-by-step verification for common operational problems
- **Prevention Tips**: Recommendations for avoiding recurring issues

### Generated Files

<output_dir>/
├── overview.md
│   High-level summary of the issue, scope, impact, and affected AWS services.

├── symptoms.md
│   Observable symptoms, error messages, and user-facing indicators.

├── quick-triage.md
│   Fast checks intended for the first 5–10 minutes of investigation.

├── decision-tree.mmd
│   Mermaid flowchart representing if/then troubleshooting logic and decision paths.

├── decision-tree.png
│   Rendered PNG image of the decision tree (generated by the runtime from decision-tree.mmd).

├── aws-specific-checks.md
│   Deep-dive checks tailored to the affected AWS services (e.g. API Gateway, Lambda, DynamoDB, S3, SSM).

├── cli-commands.sh
│   Copy/paste-ready AWS CLI and related commands used during investigation.

├── metrics-and-logs.md
│   CloudWatch metrics, logs, and signals to inspect, including correlation guidance.

├── common-root-causes.md
│   Frequently observed production root causes for the given failure pattern.

├── escalation.md
│   Severity-based escalation criteria and procedures, including when to engage AWS Support or the AWS TAM, aligned with RPO = 4 hours and RTO = 24 hours.

└── prevention.md
    Long-term remediation actions, guardrails, and preventative best practices.


## Troubleshooting

### Poetry Virtual Environment Issues
- Ensure Poetry is configured to create venv in project: `poetry config virtualenvs.in-project true`
- Activate with: `poetry shell`
- Check status with: `poetry env list`

### AWS Credentials
- Verify credentials: `aws sts get-caller-identity`
- Ensure profile is set: `export AWS_PROFILE=your-profile`
- Check Bedrock model access in AWS console

### Port Already in Use
- Local dev server uses port 8080
- Kill processes if needed: `lsof -ti:8080 | xargs kill -9`

## Resources

- [Bedrock AgentCore Documentation](https://aws.github.io/bedrock-agentcore-starter-toolkit/)
- [Strands Agents Documentation](https://docs.strands.ai/)
- [AWS Bedrock Console](https://console.aws.amazon.com/bedrock/)
