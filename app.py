import os
import smtplib
from email.message import EmailMessage
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename

# --- CONFIGURAÇÕES DE E-MAIL ---
# Seu e-mail (remetente)
EMAIL_REMETENTE = "matheushenriquesantana2007@gmail.com"
# Sua senha/chave de app (leia a seção de ATENÇÃO abaixo)
SENHA_EMAIL = "pcvu ejci bhnc lkyk" 
# O e-mail que receberá os pedidos
EMAIL_DESTINATARIO = "matheusroraima2007@gmail.com"

# --- CONFIGURAÇÕES DO FLASK ---
app = Flask(__name__)
# Pasta onde os arquivos serão salvos temporariamente
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# Limite de tamanho de arquivo (ex: 16MB) - ajuste conforme sua necessidade
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 

# Tipos de arquivos permitidos
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}

def allowed_file(filename):
    # Verifica se a extensão do arquivo é permitida
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def send_email_with_attachments(subject, body, sender_email, recipient_email, password, attachments):
    """Função para enviar e-mail com anexos."""
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg.set_content(body)

    # Anexa os arquivos
    for filepath in attachments:
        try:
            with open(filepath, 'rb') as f:
                file_data = f.read()
                file_name = os.path.basename(filepath)
            
            # Tenta determinar o tipo de anexo, caso contrário, usa 'application/octet-stream'
            import mimetypes
            mime_type, _ = mimetypes.guess_type(file_name)
            if mime_type is None:
                mime_type = 'application/octet-stream'
            maintype, subtype = mime_type.split('/', 1)

            msg.add_attachment(file_data, maintype=maintype, subtype=subtype, filename=file_name)
        except Exception as e:
            print(f"Erro ao anexar arquivo {filepath}: {e}")
            # Continua o envio, mas sem este anexo

    # Conecta ao servidor SMTP (Gmail) e envia
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(sender_email, password)
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"Erro ao enviar e-mail: {e}")
        return False

@app.route('/', methods=['GET', 'POST'])
def upload_form():
    message = None
    status = None
    
    if request.method == 'POST':
        nome = request.form.get('nome')
        email_cliente = request.form.get('email_cliente')
        observacoes = request.form.get('observacoes')
        
        # 1. Checa se o formulário tem a parte de arquivo
        if 'arquivo' not in request.files:
            message = "Erro: O formulário deve ter um campo de arquivo."
            status = "error"
            return render_template('index.html', message=message, status=status)
        
        files = request.files.getlist('arquivo')
        uploaded_filepaths = []
        
        if not files or files[0].filename == '':
            message = "Erro: Nenhum arquivo selecionado."
            status = "error"
            return render_template('index.html', message=message, status=status)

        # 2. Salva os arquivos temporariamente
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                uploaded_filepaths.append(filepath)
            else:
                message = "Erro: Tipo de arquivo não permitido ou nome de arquivo inválido."
                status = "error"
                # Remove arquivos já salvos se houver erro
                for p in uploaded_filepaths:
                    os.remove(p)
                return render_template('index.html', message=message, status=status)

        # 3. Prepara e envia o e-mail
        subject = f"NOVO PEDIDO DE IMPRESSÃO de {nome} ({email_cliente})"
        body = f"""
        Detalhes do Pedido:
        - Nome do Cliente: {nome}
        - E-mail do Cliente: {email_cliente}
        - Observações:
        {observacoes}

        Arquivos anexados: {', '.join([os.path.basename(p) for p in uploaded_filepaths])}
        """

        success = send_email_with_attachments(
            subject, 
            body, 
            EMAIL_REMETENTE, 
            EMAIL_DESTINATARIO, 
            SENHA_EMAIL, 
            uploaded_filepaths
        )

        # 4. Limpa os arquivos temporários (seja o envio um sucesso ou não)
        for p in uploaded_filepaths:
            try:
                os.remove(p)
            except OSError as e:
                print(f"Erro ao remover arquivo {p}: {e}")

        # 5. Feedback para o usuário
        if success:
            message = "Sucesso! Seu pedido de impressão foi enviado. Entraremos em contato em breve."
            status = "success"
        else:
            message = "Erro ao enviar o e-mail. Por favor, tente novamente mais tarde ou entre em contato."
            status = "error"
            
        return render_template('index.html', message=message, status=status)

    # Requisição GET (primeira vez que acessa a página)
    return render_template('index.html', message=None)

if __name__ == '__main__':
    # Cria a pasta de uploads se não existir
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    
    # Executa o aplicativo. Em um ambiente de produção, use Gunicorn ou similar.
    app.run(debug=True)