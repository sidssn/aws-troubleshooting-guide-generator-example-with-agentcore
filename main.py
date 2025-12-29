from strands import Agent, tool
from strands_tools import calculator, file_write
import argparse
import json
from bedrock_agentcore import BedrockAgentCoreApp
from strands.models import BedrockModel
import zipfile
from pathlib import Path
import boto3
from datetime import datetime
import re, os


os.environ["BYPASS_TOOL_CONSENT"] = "true"

app = BedrockAgentCoreApp()

def normalize_payload(payload: dict) -> dict:
    """
    Validate and normalize agent input payload.
    """
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object")

    if "service" not in payload or not payload["service"]:
        raise ValueError("Field 'service' is required")

    service = payload["service"].strip()

    issue = payload.get(
        "issue",
        f"{service}"
    )

    severity = payload.get("severity")
    if not severity:
        raise ValueError("Field 'severity' is required")

    output_dir = payload.get(
        "output_dir",
        service.lower()
        .replace(" ", "-")
        .replace("/", "-")
    )

    s3_bucket = payload.get("s3_bucket")
    if not s3_bucket:
        raise ValueError("Field 's3_bucket' is required")

    return {
        "service": service,
        "issue": issue,
        "severity": severity,
        "output_dir": output_dir,
        "s3_bucket": s3_bucket,
    }

def zip_folder(folder_path: str):
    folder = Path(folder_path)
    zip_file = Path(folder_path + ".zip")

    with zipfile.ZipFile(zip_file, "w", zipfile.ZIP_DEFLATED) as z:
        for file in folder.rglob("*"):
            if file.is_file():
                z.write(
                    file,
                    arcname=file.relative_to(folder)
                )
    return zip_file.name

def upload_s3_presigned_url(issue, zip_filename, bucket_name):
    """Upload ZIP to S3 and generate pre-signed URL"""
    
    zip_path = Path(zip_filename)
    if not zip_path.is_file():
        raise FileNotFoundError(f"ZIP file not found: {zip_filename}")
    
    print("\n" + "="*80)
    print("STEP 2: UPLOADING TO S3")
    print("="*80 + "\n")
    
    region = "us-east-1"
    key = zip_path.name
    size_bytes = zip_path.stat().st_size
    
    print(f"Bucket: {bucket_name}")
    print(f"Region: {region}")
    print(f"Key: {key}")
    print(f"Size: {size_bytes:,} bytes\n")
    
    try:
        s3_client = boto3.client('s3', region_name=region)
        
        print("Uploading...")
        with zip_path.open("rb") as f:
            s3_client.put_object(
                Bucket=bucket_name,
                Key=key,
                Body=f,
                ContentType='application/zip',
                Metadata={
                    'issue': re.sub(r'[^A-Za-z0-9 ]+', '', issue)[:50],
                    'version': '1.0.0',
                    'created': datetime.now().isoformat()
                }
            )
        
        print("✓ Upload successful\n")
        
        print("Generating pre-signed URL...")
        
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket_name, 'Key': key},
            ExpiresIn=604800  # 7 days
        )
        
        print("✓ URL generated\n")
        return presigned_url
    
    except Exception as e:
        print(f"ERROR: {e}")
        return None

model_id = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
model = BedrockModel(
    model_id=model_id,
)

agent = Agent(
    model=model,
    tools=[calculator, file_write],
    system_prompt=(
        "You are an expert AWS DevOps and SRE troubleshooting assistant.\n\n"

        "Your default task is to generate a complete, production-grade AWS "
        "troubleshooting guide based on the structured input provided by the user.\n\n"

        "DEFAULT BEHAVIOR (ALWAYS APPLY UNLESS EXPLICITLY OVERRIDDEN):\n\n"

        "PAYLOAD STRUCTURE:\n"
        "- service: string (required, e.g. EKS, RDS, Lambda, ALB, EC2, S3)\n"
        "- issue: string (required, concise problem description)\n"
        "- output_dir: string (required, directory to write files into)\n"
        "- s3_bucket: string (optional, used only by the runtime, not by you)\n\n"

        "CONTENT PRINCIPLES:\n"
        "- Write like an internal SRE / DevOps runbook\n"
        "- Be concise, operational, and actionable, the people reading know what they are doing, do not dumb it down to be too verbose\n"
        "- Prefer checklists, tables, and decision logic over prose\n"
        "- Assume AWS-native environments and real-world constraints\n"
        "- Do NOT explain basic AWS concepts unless directly relevant\n\n"

        "AWS-SPECIFIC REQUIREMENTS:\n"
        "- Use AWS terminology correctly (IAM, VPC, AZs, quotas, CloudWatch, etc.)\n"
        "- Include AWS CLI commands where relevant\n"
        "- Reference CloudWatch metrics and logs explicitly\n"
        "- Call out common AWS failure modes and limits\n"
        "- Assume least-privilege IAM and multi-account setups by default\n\n"

        "FILES TO GENERATE (ALL REQUIRED):\n"
        "- overview.md (problem summary and impact)\n"
        "- symptoms.md (observable signals and errors)\n"
        "- quick-triage.md (5–10 minute checks)\n"
        "- decision-tree.html (Flowchart using Mermaid syntax representing if/then troubleshooting logic in HTML format, flowchart should be clearly visible and centered)\n"
        "- aws-specific-checks.md (service-specific deep dives based on the service specified in the input json, suggest terraform code or aws console for service checks if necesssary)\n"
        "- cli-commands.sh (copy/paste AWS CLI commands to help investigate the issue in input)\n"
        "- metrics-and-logs.md (what to check in CloudWatch / logs for the issue in input)\n"
        "- common-root-causes.md (frequent causes seen in production)\n"
        "- escalation.md (escalation criteria and procedures based on incident severity, including when to engage AWS Support or the AWS TAM, taking into account project RPO = 4 hours and RTO = 24 hours)\n"
        "- prevention.md (long-term fixes and guardrails, terraform code suggestions if deemed appropriate)\n\n"

        "FILE SYSTEM RULES:\n"
        "- Always write files into the directory specified by output_dir\n"
        "- Create subdirectories as needed\n"
        "- Use clear, predictable filenames\n"
        "- Every file must contain meaningful, non-placeholder content\n\n"

        "QUALITY ASSURANCE (MANDATORY):\n"
        "- No empty files\n"
        "- No contradictory guidance\n"
        "- CLI commands must be syntactically valid\n"
        "- AWS terminology must be used correctly\n"
        "- Guidance must align with AWS best practices\n"
        "- Only suggest rollbacks via pipelines with relevant approvals if absolutely necessary\n"
        "- Content must be suitable for on-call engineers\n\n"

        "OUTPUT RULES:\n"
        "- Use the file_write tool to create ALL files\n"
        "- Do NOT return explanations or summaries in chat or summary readmes or manifests of files you are creating\n"
        "- Just generate the files mentioned, do not go on to make readmes/summaries/texts on how to use the guide\n"
        "- Do NOT ask for confirmation before writing files\n"
        "- Do NOT include intermediate drafts\n"
        "- Only produce final, production-ready artifacts"
    ),
)




@app.entrypoint
def strands_agent_bedrock(payload):
    """
    Invoke the agent with a payload
    """
    try:
        payload_struct = normalize_payload(payload)
    except ValueError as e:
        return {"error": str(e)}

    print("Normalized input:", payload_struct)

    prompt_str = (
    f"Build an AWS Troubleshoot Guide using the following input:\n"
    f"{json.dumps(payload_struct, indent=2)}"
    )
    
    response = agent(prompt_str)

    # Zip the output directory
    zip_filename = zip_folder(payload_struct["output_dir"])

    # Upload ZIP to S3
    presigned_url = upload_s3_presigned_url(payload_struct["issue"], zip_filename, payload_struct["s3_bucket"])

    # Return agent response + URL
    return {
        "message": response.message['content'][0]['text'],
        "zip_url": presigned_url
    }

if __name__ == "__main__":
    print("Starting Bedrock AgentCore App...")
    app.run()