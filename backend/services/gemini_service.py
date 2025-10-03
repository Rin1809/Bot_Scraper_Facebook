import os
import json
import google.generativeai as genai

def build_prompt(post):
    post_data = json.dumps({
        "postId": post.get("postId"),
        "postAuthor": post.get("author"),
        "postContent": post.get("content"),
    }, indent=2, ensure_ascii=False)

    return f"""
Bạn là trợ lý AI chuyên phân tích dữ liệu cho môi giới BĐS Việt Nam.
Phân tích dữ liệu JSON sau từ một bài đăng Facebook để tìm khách hàng tiềm năng.

Dữ liệu:
{post_data}

Yêu cầu:
Trả về ĐÚNG định dạng JSON, không giải thích gì thêm.
{{
  "postAnalysis": {{
    "isPotentialLead": "boolean",
    "leadScore": "number",
    "reasoning": "string",
    "customerProfile": {{
      "name": "string",
      "demandType": "string",
      "propertyType": "string",
      "budget": "string",
      "location": "string",
      "keyInfo": ["string"]
    }},
    "suggestedAction": "string"
  }}
}}
"""

def analyze_post(post):
    """
    Analyzes a post using the Gemini API.
    """
    try:
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        model = genai.GenerativeModel("gemini-1.5-flash-latest")
        
        prompt = build_prompt(post)
        
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                response_mime_type="application/json"
            )
        )
        
        analysis_result = json.loads(response.text)
        return analysis_result

    except Exception as e:
        print(f"AI analysis failed for post {post.get('postId')}: {e}")
        return None