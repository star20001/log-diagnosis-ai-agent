import smtplib
from email.mime.text import MIMEText
from email.header import Header
from typing import Optional

class EmailSender:
    """
    邮件发送工具:通过SMTP协议发送邮件(用于叶子节点通知负责人)
    """
    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        sender_email: str,
        sender_password: str  # 邮箱密码或授权码
    ):
        self.smtp_server = smtp_server  # SMTP服务器地址(如"smtp.qq.com")
        self.smtp_port = smtp_port  # SMTP端口(如465)
        self.sender_email = sender_email  # 发件人邮箱
        self.sender_password = sender_password  # 发件人密码/授权码

    def send(
        self,
        recipient: str,
        subject: str,
        content: str
    ) -> bool:
        """
        发送邮件
        
        :param recipient: 收件人邮箱
        :param subject: 邮件标题
        :param content: 邮件内容
        :return: 发送成功返回True,失败返回False
        """
        if not recipient:
            print("⚠️ Recipient email is empty, skip sending")
            return False

        # 构建邮件内容(纯文本格式)
        msg = MIMEText(content, "plain", "utf-8")
        msg["From"] = Header(f"TSG Diagnosis System <{self.sender_email}>", "utf-8")
        msg["To"] = Header(recipient, "utf-8")
        msg["Subject"] = Header(subject, "utf-8")

        try:
            # 连接SMTP服务器并发送邮件(使用SSL加密)
            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port) as server:
                server.login(self.sender_email, self.sender_password)
                server.sendmail(self.sender_email, [recipient], msg.as_string())
            print(f"✅ Email sent to: {recipient} (Subject: {subject})")
            return True
        except Exception as e:
            print(f"❌ Failed to send email: {str(e)}")
            return False