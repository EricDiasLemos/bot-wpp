const axios = require('axios');
const qrCode = require('qrcode');
const qrcode = require('qrcode-terminal');
const { Client, LocalAuth } = require('whatsapp-web.js');

const API_URL = process.env.API_URL || 'http://127.0.0.1:5000/mensagem';
const QR_STATUS_URL = process.env.QR_STATUS_URL || 'http://127.0.0.1:5000/bot/qr';
const AUTH_PATH = process.env.WWEBJS_AUTH_PATH || '.wwebjs_auth';
const CHROME_PATH = process.env.PUPPETEER_EXECUTABLE_PATH;

const client = new Client({
    authStrategy: new LocalAuth({
        dataPath: AUTH_PATH
    }),
    puppeteer: {
        executablePath: CHROME_PATH,
        args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
    }
});

const atendimentos = {};

function criarMenu() {
    return [
        '🏗️ *Tudo NaBica - Materiais de Construção*',
        '',
        'Como podemos ajudar?',
        '',
        '1️⃣ Fazer orçamento',
        '2️⃣ Consultar produto',
        '3️⃣ Entrega / frete',
        '4️⃣ Formas de pagamento',
        '5️⃣ Falar com atendente',
        '6️⃣ Encerrar atendimento'
    ].join('\n');
}

async function responderViaApi(usuario, mensagem) {
    const response = await axios.post(
        API_URL,
        { usuario, mensagem },
        { timeout: 10000 }
    );

    return response.data?.resposta || 'Nao recebi uma resposta valida da API.';
}

async function publicarEstadoQr(payload) {
    try {
        await axios.post(QR_STATUS_URL, payload, { timeout: 10000 });
    } catch (error) {
        console.error(
            'Erro ao publicar status do QR:',
            error.response?.data?.erro || error.message
        );
    }
}

client.on('qr', async (qr) => {
    qrcode.generate(qr, { small: true });
    console.log('QR code gerado. Escaneie com o WhatsApp.');

    const qrDataUrl = await qrCode.toDataURL(qr);
    await publicarEstadoQr({
        status: 'aguardando_leitura',
        qr_text: qr,
        qr_data_url: qrDataUrl,
        message: 'QR disponivel para autenticacao.'
    });
});

client.on('ready', async () => {
    console.log('Bot conectado.');
    await publicarEstadoQr({
        status: 'conectado',
        qr_text: null,
        qr_data_url: null,
        message: 'Bot autenticado e conectado.'
    });
});

client.on('auth_failure', async (message) => {
    console.error('Falha na autenticacao:', message);
    await publicarEstadoQr({
        status: 'falha_autenticacao',
        qr_text: null,
        qr_data_url: null,
        message
    });
});

client.on('disconnected', async (reason) => {
    console.error('Bot desconectado:', reason);
    await publicarEstadoQr({
        status: 'desconectado',
        qr_text: null,
        qr_data_url: null,
        message: String(reason || 'Bot desconectado.')
    });
});

client.on('message', async (msg) => {

    const numero = msg.from;
    const texto = (msg.body || '').trim().toLowerCase();

    if (!atendimentos[numero]) {

        atendimentos[numero] = {
            inicio: new Date(),
            etapa: 'menu'
        };

        await msg.reply(criarMenu());
        return;
    }

    const sessao = atendimentos[numero];

    if (texto === '6' || texto.includes('encerrar')) {

        delete atendimentos[numero];

        await msg.reply(
            '✅ Atendimento encerrado.\n\nObrigado por entrar em contato com a *Tudo NaBica*!'
        );

        return;
    }

    if (sessao.etapa === 'menu') {

        switch (texto) {

            case '1':

                sessao.etapa = 'orcamento';

                await msg.reply(
                    [
                        '📋 *Orçamento*',
                        '',
                        'Envie as informações:',
                        '',
                        '• Produto',
                        '• Quantidade',
                        '• Cidade para entrega',
                        '',
                        'Exemplo:',
                        'Cimento 20 sacos - Contagem'
                    ].join('\n')
                );

                return;

            case '2':

                sessao.etapa = 'consulta_produto';

                await msg.reply(
                    '🔎 Qual produto você deseja consultar?\n\nEx: cimento, areia, brita'
                );

                return;

            case '3':

                sessao.etapa = 'frete';

                await msg.reply(
                    '🚚 Informe seu CEP ou cidade para calcular o frete.'
                );

                return;

            case '4':

                await msg.reply(
                    [
                        '💳 *Formas de pagamento:*',
                        '',
                        '• Pix',
                        '• Cartão (até 10x)',
                        '• Boleto',
                        '',
                        'Para orçamento escolha opção *1*.'
                    ].join('\n')
                );

                return;

            case '5':

                await msg.reply(
                    '👨‍💼 Vou encaminhar você para um atendente. Aguarde um momento.'
                );

                return;

            default:

                await msg.reply('Escolha uma opção válida do menu.');
                return;
        }
    }

    try {

        const resposta = await responderViaApi(numero, msg.body);

        await msg.reply(resposta);

    } catch (error) {

        console.error(error);

        await msg.reply(
            '⚠️ Não consegui processar sua solicitação agora.'
        );
    }
});

client.initialize().catch((error) => {
    console.error('Erro ao inicializar o bot:', error);
    process.exitCode = 1;
});
