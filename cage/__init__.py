import uuid
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt
from models import Plan, AuthorizationToken, AuditRecord
from config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_SECONDS, DB_PATH, AUDIT_LOG_PATH


class CAGE:
    def __init__(self):
        self._init_database()
        self._used_tokens = set()

    def _init_database(self):
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_records (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                user_id TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                token_json TEXT,
                execution_result_json TEXT,
                pre_verification_json TEXT,
                post_verification_json TEXT,
                status TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()

    def authorize(self, plan: Plan) -> AuthorizationToken:
        expires_at = datetime.now() + timedelta(seconds=ACCESS_TOKEN_EXPIRE_SECONDS)
        
        payload = {
            "plan_id": plan.id,
            "exp": expires_at.timestamp(),
            "jti": str(uuid.uuid4()),
        }
        
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
        
        return AuthorizationToken(
            token=token,
            plan_id=plan.id,
            expires_at=expires_at,
        )

    def validate_token(self, token: AuthorizationToken) -> bool:
        if token.token in self._used_tokens:
            return False
        
        if not token.is_valid():
            return False
        
        try:
            payload = jwt.decode(token.token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload.get("plan_id") == token.plan_id
        except Exception:
            return False

    def mark_token_used(self, token: AuthorizationToken) -> None:
        self._used_tokens.add(token.token)

    def audit(self, record: AuditRecord) -> None:
        self._write_to_sqlite(record)
        self._write_to_log_file(record)

    def _write_to_sqlite(self, record: AuditRecord) -> None:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO audit_records 
            (id, timestamp, user_id, plan_json, token_json, execution_result_json,
             pre_verification_json, post_verification_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record.id,
            record.timestamp.isoformat(),
            record.user_id,
            json.dumps(record.plan.model_dump(), default=str, ensure_ascii=False),
            json.dumps(record.authorization_token.model_dump(), default=str, ensure_ascii=False) if record.authorization_token else None,
            json.dumps(record.execution_result.model_dump(), default=str, ensure_ascii=False) if record.execution_result else None,
            json.dumps(record.pre_verification.model_dump(), default=str, ensure_ascii=False) if record.pre_verification else None,
            json.dumps(record.post_verification.model_dump(), default=str, ensure_ascii=False) if record.post_verification else None,
            record.status,
        ))
        
        conn.commit()
        conn.close()

    def _write_to_log_file(self, record: AuditRecord) -> None:
        log_entry = {
            "id": record.id,
            "timestamp": record.timestamp.isoformat(),
            "user_id": record.user_id,
            "plan": record.plan.model_dump(),
            "status": record.status,
        }
        
        if record.authorization_token:
            log_entry["authorization_token"] = record.authorization_token.model_dump()
        if record.execution_result:
            log_entry["execution_result"] = record.execution_result.model_dump()
        if record.pre_verification:
            log_entry["pre_verification"] = record.pre_verification.model_dump()
        if record.post_verification:
            log_entry["post_verification"] = record.post_verification.model_dump()
        
        with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, default=str, ensure_ascii=False) + "\n")

    def get_audit_record(self, record_id: str) -> Optional[AuditRecord]:
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM audit_records WHERE id = ?', (record_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return None
        
        plan_data = json.loads(row[3])
        token_data = json.loads(row[4]) if row[4] else None
        execution_data = json.loads(row[5]) if row[5] else None
        pre_verify_data = json.loads(row[6]) if row[6] else None
        post_verify_data = json.loads(row[7]) if row[7] else None
        
        record = AuditRecord(
            id=row[0],
            timestamp=datetime.fromisoformat(row[1]),
            user_id=row[2],
            plan=Plan(**plan_data),
            authorization_token=AuthorizationToken(**token_data) if token_data else None,
            execution_result=execution_data,
            pre_verification=pre_verify_data,
            post_verification=post_verify_data,
            status=row[8],
        )
        
        conn.close()
        return record