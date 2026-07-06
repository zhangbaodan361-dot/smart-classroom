import os
import logging
import random
import uuid
from dotenv import load_dotenv
from faker import Faker
from supabase import create_client, Client
from datetime import datetime, timezone, timedelta

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('seed_data.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_SERVICE_KEY = os.getenv('SUPABASE_SERVICE_KEY')

if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
    logger.error("SUPABASE_URL 和 SUPABASE_SERVICE_KEY 必须在 .env 文件中配置")
    raise EnvironmentError("缺少 Supabase 配置")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

fake = Faker('zh_CN')

def create_teacher(username: str = 'teacher_demo') -> dict:
    try:
        email = f'{username}@demo.com'
        password = 'Password123!'
        
        existing_users = supabase.auth.admin.list_users()
        existing_user = next((u for u in existing_users if u.email == email), None)
        
        if existing_user:
            logger.info(f"教师用户已存在: {existing_user.id}")
            teacher_id = existing_user.id
        else:
            response = supabase.auth.admin.create_user({
                'email': email,
                'password': password,
                'email_confirm': True
            })
            if response.user:
                logger.info(f"教师用户创建成功: {response.user.id}")
                teacher_id = response.user.id
            else:
                logger.error("教师用户创建失败")
                return None
        
        existing_profile = supabase.table('profiles').select('id').eq('id', teacher_id).execute()
        if existing_profile.data:
            logger.info(f"教师资料已存在: {teacher_id}")
            return {'id': teacher_id, 'username': username}
        
        profile_response = supabase.table('profiles').insert({
            'id': teacher_id,
            'username': username,
            'role': 'teacher'
        }).execute()
        
        if profile_response.data:
            logger.info("教师资料创建成功")
            return {'id': teacher_id, 'username': username}
        else:
            logger.error("教师资料创建失败")
            return None
    except Exception as e:
        logger.error(f"创建教师用户失败: {str(e)}", exc_info=True)
        raise

def create_class(teacher_id: str) -> dict:
    try:
        class_data = {
            'teacher_id': teacher_id,
            'class_name': '2024级计算机科学与技术1班',
            'course_name': '数据结构与算法'
        }
        response = supabase.table('classes').insert(class_data).execute()
        if response.data:
            logger.info(f"班级创建成功: {response.data[0]['id']}")
            return response.data[0]
        else:
            logger.error("班级创建失败")
            return None
    except Exception as e:
        logger.error(f"创建班级失败: {str(e)}", exc_info=True)
        raise

def create_students(class_id: str, count: int = 20) -> list:
    students = []
    for i in range(count):
        try:
            student_data = {
                'class_id': class_id,
                'student_no': f'2024{i + 1:04d}',
                'name': fake.name(),
                'current_weight': round(random.uniform(0.8, 1.5), 2),
                'oj_score': random.randint(100, 2000),
                'github_contrib': random.randint(0, 100)
            }
            response = supabase.table('students').insert(student_data).execute()
            if response.data:
                students.append(response.data[0])
                logger.info(f"学生 {student_data['name']} 创建成功")
            else:
                logger.warning(f"学生 {student_data['name']} 创建失败")
        except Exception as e:
            logger.error(f"创建学生失败 (学号: {student_data.get('student_no')}): {str(e)}", exc_info=True)
            continue
    logger.info(f"共创建 {len(students)} 名学生")
    return students

def create_interactions(class_id: str, student_ids: list, count: int = 5) -> list:
    interaction_types = ['question', 'code', 'discuss']
    interactions = []
    now = datetime.now(timezone.utc)
    for _ in range(count):
        try:
            interaction_data = {
                'class_id': class_id,
                'student_id': random.choice(student_ids),
                'type': random.choice(interaction_types),
                'quality_rating': random.randint(1, 5),
                'timestamp': (now - timedelta(days=random.randint(0, 7))).isoformat(),
                'note': fake.sentence()[:100]
            }
            response = supabase.table('interactions').insert(interaction_data).execute()
            if response.data:
                interactions.append(response.data[0])
                logger.info(f"互动记录创建成功: {interaction_data['type']}")
            else:
                logger.warning(f"互动记录创建失败")
        except Exception as e:
            logger.error(f"创建互动记录失败: {str(e)}", exc_info=True)
            continue
    logger.info(f"共创建 {len(interactions)} 条互动记录")
    return interactions

def verify_data(class_id: str, student_ids: list):
    try:
        class_count = supabase.table('classes').select('id').eq('id', class_id).execute()
        student_count = supabase.table('students').select('id').eq('class_id', class_id).execute()
        interaction_count = supabase.table('interactions').select('id').eq('class_id', class_id).execute()
        
        logger.info(f"\n=== 数据验证结果 ===")
        logger.info(f"班级数量: {len(class_count.data)}")
        logger.info(f"学生数量: {len(student_count.data)}")
        logger.info(f"互动记录数量: {len(interaction_count.data)}")
        
        if len(class_count.data) == 1 and len(student_count.data) >= 1 and len(interaction_count.data) >= 1:
            logger.info("数据验证通过！")
        else:
            logger.warning("数据验证未完全通过，请检查")
    except Exception as e:
        logger.error(f"数据验证失败: {str(e)}", exc_info=True)
        raise

def main():
    logger.info("=== 开始执行测试数据初始化 ===")
    try:
        teacher = create_teacher()
        if not teacher:
            logger.error("无法获取教师用户，终止执行")
            return
        
        class_data = create_class(teacher['id'])
        if not class_data:
            logger.error("无法创建班级，终止执行")
            return
        
        students = create_students(class_data['id'], count=20)
        if not students:
            logger.warning("未创建任何学生，继续执行")
        
        student_ids = [s['id'] for s in students]
        create_interactions(class_data['id'], student_ids, count=5)
        
        verify_data(class_data['id'], student_ids)
        
        logger.info("=== 测试数据初始化完成 ===")
        
    except Exception as e:
        logger.error(f"执行过程中发生错误: {str(e)}", exc_info=True)
        raise

if __name__ == '__main__':
    main()