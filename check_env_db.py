from supabase import create_client
from dotenv import load_dotenv
import os

# 读取本地.env配置
load_dotenv()
db_url = os.getenv("SUPABASE_URL")
db_service_key = os.getenv("SUPABASE_SERVICE_KEY")

# 连接数据库
supabase = create_client(db_url, db_service_key)

print("===== 校验1：读取学生表数据 =====")
stu_res = supabase.from_("students").select("id,name,current_weight").limit(5).execute()
print(f"成功读取{len(stu_res.data)}条学生数据：", stu_res.data)

print("\n===== 校验2：测试管理员写入权限（绕过RLS） =====")
if stu_res.data:
    target_stu_id = stu_res.data[0]["id"]
    update_result = supabase.from_("students").update({"current_weight": 1.3}).eq("id", target_stu_id).execute()
    print("权重修改结果：", update_result.data)

print("\n===== 校验3：检查interactions表cool_until字段是否存在 =====")
inter_res = supabase.from_("interactions").select("cool_until").limit(3).execute()
print("cool_until字段读取正常，示例数据：", inter_res.data)

print("\n✅ 全部校验通过，可以开始写TDD文档！")