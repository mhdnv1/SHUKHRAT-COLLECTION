from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pathlib import Path
font='/System/Library/Fonts/Supplemental/Arial.ttf'
pdfmetrics.registerFont(TTFont('Body',font))
pdfmetrics.registerFont(TTFont('Bold','/System/Library/Fonts/Supplemental/Arial Bold.ttf'))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleRU',fontName='Bold',fontSize=25,leading=30,textColor=HexColor('#17251e'),spaceAfter=12))
styles.add(ParagraphStyle(name='SubRU',fontName='Body',fontSize=10,leading=15,textColor=HexColor('#647269'),spaceAfter=20))
styles.add(ParagraphStyle(name='QuestionRU',fontName='Bold',fontSize=12,leading=16,spaceBefore=12,spaceAfter=6,keepWithNext=True))
styles.add(ParagraphStyle(name='BodyRU',fontName='Body',fontSize=10.5,leading=16,spaceAfter=8))
pages=[[
('Как заказать? Как купить товар? Как оформить заказ?', 'Откройте карточку товара на сайте SHUKHRAT COLLECTION. Выберите доступный размер, если у товара есть размеры. В блоке «Способы заказа» нажмите удобную кнопку: Авито, WhatsApp или Telegram. Свяжитесь с продавцом и согласуйте детали покупки.'),
('Как заказать через Авито?', 'Нажмите «Заказать на Авито» в карточке товара. Если для товара добавлена ссылка, откроется его объявление на Авито. Дальнейшие детали заказа согласуйте с продавцом там. Если кнопки нет, воспользуйтесь другим способом заказа в карточке товара.'),
('Как заказать через WhatsApp или Telegram?', 'Выберите размер и нажмите кнопку заказа в WhatsApp или Telegram. Для поддерживаемой ссылки на личный чат подготовится сообщение с названием товара, артикулом, выбранным размером и ссылкой на товар. Проверьте текст и отправьте его продавцу самостоятельно. Если текст не подставился, используйте копирование сообщения на сайте.'),
('Нажатие кнопки заказа уже оформляет покупку?', 'Нет. Кнопка открывает способ связи с продавцом. Сообщение не отправляется автоматически. Наличие, размер и детали покупки нужно подтвердить в переписке.'),
('Что написать продавцу?', 'Укажите название товара, его артикул и желаемый размер. Для обуви при необходимости укажите длину стопы в сантиметрах. Артикул находится в характеристиках карточки товара под названием «Артикул магазина».'),
('Какие способы заказа доступны?', 'В магазине предусмотрены Авито, WhatsApp и Telegram. Для конкретного товара используйте только кнопки, которые отображаются в его карточке. Доступные способы заказа могут меняться.')], [
('Как выбрать размер обуви?', 'Измерьте обе стопы от пятки до самого длинного пальца. Сравните большее значение с замерами конкретной модели в карточке товара. Сантиметры для обуви обозначают длину стопы, а не стельки. Обратите внимание на характеристику посадки: соответствует размеру, маломерит или большемерит. Если замеры не проверены или данных нет, уточните размер у продавца.'),
('Как выбрать размер одежды?', 'Сравните замеры изделия в карточке товара с похожей вещью, которая хорошо на вас сидит. Если указаны обхваты груди, талии или бёдер, это полные обхваты изделия, а не мерки тела и не полуобхваты. Длина изделия и рукава указываются в сантиметрах. Если замеров нет, уточните их у продавца.'),
('Как узнать цену, наличие, цвет и состояние?', 'Смотрите актуальные данные в карточке конкретного товара: цену, доступные размеры, наличие, цвет, пол, сезон и состояние. Состав характеристик зависит от категории. Если сведений нет или нужный размер недоступен, уточните информацию у продавца. Не считайте отсутствие данных подтверждением наличия.'),
('Сколько стоит доставка и сколько она занимает?', 'Способ, стоимость и сроки доставки согласуются в переписке до оформления заказа. Перед отправкой продавец покажет фотографии выбранной пары. Фиксированные тарифы и сроки в этой базе знаний не установлены.'),
('Как оплатить? Можно ли примерить или вернуть товар?', 'Условия оплаты, примерки и возврата уточняются у продавца до покупки. Конкретные способы оплаты, сроки возврата и возможность примерки в этой базе знаний не установлены.'),
('Можно ли заказать через группу или Instagram?', 'Товары также могут размещаться в группах и социальных сетях магазина. Для личного обращения по покупке используйте способы заказа на карточке товара. Ссылка на группу и ссылка на личный чат могут отличаться.'),
('Что делать, если ответа нет?', 'Обратитесь к продавцу через доступные способы заказа в карточке товара. Неизвестные условия, цены и сроки нужно уточнять, а не предполагать.')]]
story=[]
for i,items in enumerate(pages):
 if i:story.append(PageBreak())
 story.append(Paragraph('SHUKHRAT COLLECTION',styles['TitleRU']))
 story.append(Paragraph(('База знаний консультанта • Заказ и связь' if i==0 else 'База знаний консультанта • Размеры и условия')+'<br/>Актуальность: 19.10.2026. Данные конкретного товара проверяются по текущему каталогу.',styles['SubRU']))
 for q,a in items:
  story.extend([Paragraph(q,styles['QuestionRU']),Paragraph(a,styles['BodyRU'])])
def footer(c,d):
 c.setStrokeColor(HexColor('#dce3de'));c.line(44,40,551,40)
 c.setFont('Body',9);c.setFillColor(HexColor('#647269'));c.drawString(44,26,'SHUKHRAT COLLECTION | База знаний');c.drawRightString(551,26,str(d.page))
path='output/pdf/shukhrat-knowledge-base.pdf'
SimpleDocTemplate(path,pagesize=(595.28,841.89),rightMargin=44,leftMargin=44,topMargin=38,bottomMargin=54,title='SHUKHRAT COLLECTION - База знаний',author='SHUKHRAT COLLECTION').build(story,onFirstPage=footer,onLaterPages=footer)
import fitz
doc=fitz.open(path)
print('Pages:',len(doc))
for i,page in enumerate(doc):
 page.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(f'tmp/pdfs/knowledge-{i+1}.png')
 print(i+1,len(page.get_text()),page.get_text()[-80:])
