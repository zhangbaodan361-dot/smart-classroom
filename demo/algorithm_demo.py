from supabase import create_client
from dotenv import load_dotenv
import os
import random
from datetime import datetime, timedelta

# 加载环境变量
load_dotenv()
url = os.getenv("SUPABASE_URL")
service_key = os.getenv("SUPABASE_SERVICE_KEY")
supabase = create_client(url, service_key)

# ====================== 1. 批量计算班级简化版权重（修复upsert缺class_id） ======================
def calc_class_weight(class_id: str):
    config_res = supabase.from_("weight_configs").select("config_json").eq("class_id", class_id).execute()
    if not config_res.data:
        oj_rate = 0.01
        github_rate = 0.02
    else:
        cfg = config_res.data[0]["config_json"]
        oj_rate = cfg.get("oj_rate", 0.01)
        github_rate = cfg.get("github_rate", 0.02)

    stu_res = supabase.from_("students").select("id,oj_score,github_contrib").eq("class_id", class_id).execute()
    student_list = stu_res.data
    print("函数内读取学生数量：", len(student_list))

    update_count = 0
    for stu in student_list:
        w = stu["oj_score"] * oj_rate + stu["github_contrib"] * github_rate
        # update：按id精准局部更新，仅修改current_weight，不触碰其他字段
        supabase.from_("students").update({"current_weight": w}).eq("id", stu["id"]).execute()
        update_count += 1

    return {"class_id": class_id, "update_count": update_count}

# ====================== 2. 加权点名 + 冷却过滤 ======================
def random_draw(class_id: str, current_time: str, cool_hours: int = 1):
    calc_class_weight(class_id)
    stu_res = supabase.from_("students").select("id,name,current_weight").eq("class_id", class_id).execute()
    students = stu_res.data
    if not students:
        return {"code": 1002, "msg": "班级无学生", "data": None}

    usable_stu = []
    weights = []
    cool_end = (datetime.fromisoformat(current_time) + timedelta(hours=cool_hours)).isoformat()

    for s in students:
        inter_res = supabase.from_("interactions")\
            .select("cool_until")\
            .eq("student_id", s["id"])\
            .order("cool_until", desc=True)\
            .limit(1).execute()
        cool_until = inter_res.data[0]["cool_until"] if inter_res.data else None

        base_w = s["current_weight"]
        real_w = base_w * 0.3 if (cool_until and cool_until > current_time) else base_w
        usable_stu.append(s)
        weights.append(real_w)

    if sum(weights) <= 0:
        return {"code": 1003, "msg": "所有学生处于冷却期", "data": None}

    pick = random.choices(usable_stu, weights=weights, k=1)[0]
    supabase.from_("interactions").insert({
        "class_id": class_id,
        "student_id": pick["id"],
        "type": "question",
        "cool_until": cool_end
    }).execute()

    return {
        "code": 0,
        "msg": "点名成功",
        "data": {
            "student_id": pick["id"],
            "student_name": pick["name"],
            "calc_weight": pick["current_weight"]
        }
    }

# ====================== 3. 蛇形均衡分组 ======================
def create_group(class_id: str, group_num: int):
    stu_res = supabase.from_("students").select("id,name,current_weight").eq("class_id", class_id).execute()
    student_list = stu_res.data
    student_list.sort(key=lambda x: x["current_weight"], reverse=True)
    groups = [[] for _ in range(group_num)]
    idx = 0
    reverse_flag = False

    for stu in student_list:
        if reverse_flag:
            groups[group_num - 1 - idx].append(stu)
        else:
            groups[idx].append(stu)
        idx += 1
        if idx >= group_num:
            idx = 0
            reverse_flag = not reverse_flag

    return {"code": 0, "msg": "分组完成", "data": {"groups": groups}}

# ====================== 本地测试入口 ======================
if __name__ == "__main__":
    test_class_id = "45b9b8cb-8485-43cd-ae3f-f0639d7e87ed"
    now = datetime.now().isoformat()

    print("=====调试1：读取全表前5条学生（不加筛选）=====")
    all_student = supabase.from_("students").select("id,class_id,name").limit(5).execute()
    print("全表数据：", all_student.data)

    print("\n=====调试2：单独查询本班学生=====")
    stu_debug = supabase.from_("students").select("id,name,current_weight,class_id").eq("class_id", test_class_id).execute()
    print("筛选后数据长度：", len(stu_debug.data))

    print("\n=====权重计算结果=====")
    print(calc_class_weight(test_class_id))
    print("\n=====点名结果=====")
    print(random_draw(test_class_id, now, cool_hours=1))
    print("\n=====分组结果=====")
    print(create_group(test_class_id, group_num=4))