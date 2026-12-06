# -*- coding: utf-8 -*-
"""विद्यालय प्रबंधन पोर्टल - Python/Kivy संस्करण
तीन मॉड्यूल: उपस्थिति, पोषाहार, बाल गोपाल। PDF रिपोर्ट Python/Pillow से बनती है।
"""
import os, json, calendar, math, datetime, traceback
from pathlib import Path
from functools import partial

from kivy.app import App
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.utils import platform
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle

from PIL import Image, ImageDraw, ImageFont

APP_TITLE = "विद्यालय प्रबंधन पोर्टल"
MONTHS = ["जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
DEFAULT_SCHOOL = "राजकीय प्राथमिक विद्यालय लुम्भोणी जाणियों की ढाणी, चौखला"


def n(value, default=0.0):
    try:
        x = float(str(value).strip())
        return x if math.isfinite(x) else default
    except Exception:
        return default


def fmt(value, digits=2):
    return f"{n(value):,.{digits}f}"


def iso_date(value):
    return datetime.date.fromisoformat(value.strip())


def date_text(value):
    try:
        return iso_date(value).strftime("%d-%m-%Y")
    except Exception:
        return value


class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=dp(10), spacing=dp(7), size_hint_y=None, **kwargs)
        self.bind(minimum_height=self.setter('height'))
        with self.canvas.before:
            Color(0.97, 0.98, 1, 1)
            self.bg = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._update_bg, size=self._update_bg)

    def _update_bg(self, *_):
        self.bg.pos = self.pos
        self.bg.size = self.size


class SchoolHelpApp(App):
    def build(self):
        self.title = APP_TITLE
        self.data_dir = Path(self.user_data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.records_file = self.data_dir / 'balgopal_records.json'
        self.attendance_draft_file = self.data_dir / 'attendance_draft.json'
        self.font_regular = str(Path(__file__).parent / 'assets' / 'NotoSansDevanagari-Regular.ttf')
        self.font_bold = str(Path(__file__).parent / 'assets' / 'NotoSansDevanagari-Bold.ttf')
        self.root_box = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(7))
        self.nav = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(5))
        for title, key in [('📅 उपस्थिति', 'attendance'), ('🍲 पोषाहार', 'poshahar'), ('🥛 बाल गोपाल', 'milk')]:
            b = Button(text=title, font_size='14sp', background_normal='', background_color=(0.12,0.35,0.62,1))
            b.bind(on_release=partial(self.show_screen, key))
            self.nav.add_widget(b)
        self.root_box.add_widget(self.nav)
        self.body = BoxLayout(orientation='vertical')
        self.root_box.add_widget(self.body)
        self.show_screen('attendance')
        return self.root_box

    def show_screen(self, key, *_):
        self.current_screen = key
        self.body.clear_widgets()
        if key == 'attendance': self.build_attendance()
        elif key == 'poshahar': self.build_poshahar()
        else: self.build_milk()

    def label(self, text, size=14, bold=False, height=dp(30), **kwargs):
        return Label(text=str(text), font_name=self.font_bold if bold else self.font_regular,
                     font_size=f'{size}sp', size_hint_y=None, height=height,
                     color=(0.08,0.10,0.14,1), halign='left', valign='middle', **kwargs)

    def field(self, hint='', value='', multiline=False, input_filter=None, height=dp(42)):
        w = TextInput(text=str(value), hint_text=hint, multiline=multiline, input_filter=input_filter,
                      font_name=self.font_regular, font_size='14sp', size_hint_y=None, height=height,
                      padding=[dp(8), dp(8)], background_normal='', background_active='',
                      background_color=(1,1,1,1), foreground_color=(0.05,0.05,0.05,1),
                      cursor_color=(0.1,0.3,0.6,1))
        return w

    def add_field(self, parent, title, value='', hint='', multiline=False, input_filter=None):
        parent.add_widget(self.label(title, 13, True, dp(25)))
        w = self.field(hint or title, value, multiline, input_filter, dp(72) if multiline else dp(42))
        parent.add_widget(w)
        return w

    def action(self, parent, title, callback, color=(0.12,0.38,0.66,1)):
        b = Button(text=title, size_hint_y=None, height=dp(44), font_name=self.font_regular,
                   font_size='14sp', background_normal='', background_color=color)
        b.bind(on_release=lambda *_: callback())
        parent.add_widget(b)
        return b

    def scroll_page(self):
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(5))
        content = BoxLayout(orientation='vertical', spacing=dp(9), padding=[dp(4),dp(5)], size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        scroll.add_widget(content)
        self.body.add_widget(scroll)
        return content

    def notice(self, message, title='सूचना'):
        box = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=message, font_name=self.font_regular, color=(0.1,0.1,0.1,1)))
        btn = Button(text='ठीक है', font_name=self.font_regular, size_hint_y=None, height=dp(42))
        box.add_widget(btn)
        pop = Popup(title=title, content=box, size_hint=(.9,.42), auto_dismiss=False)
        btn.bind(on_release=pop.dismiss)
        pop.open()

    def make_pdf(self, filename, title, lines, table=None, landscape=True, col_widths=None):
        """Hindi glyph shaping के लिए Pillow RAQM से high-resolution PDF page."""
        W, H = (3508, 2480) if landscape else (2480, 3508)
        img = Image.new('RGB', (W,H), 'white')
        d = ImageDraw.Draw(img)
        try:
            regular = ImageFont.truetype(self.font_regular, 34, layout_engine=ImageFont.Layout.RAQM)
            bold = ImageFont.truetype(self.font_bold, 42, layout_engine=ImageFont.Layout.RAQM)
            small = ImageFont.truetype(self.font_regular, 26, layout_engine=ImageFont.Layout.RAQM)
            tiny = ImageFont.truetype(self.font_regular, 21, layout_engine=ImageFont.Layout.RAQM)
        except Exception:
            regular = ImageFont.truetype(self.font_regular, 34)
            bold = ImageFont.truetype(self.font_bold, 42)
            small = ImageFont.truetype(self.font_regular, 26)
            tiny = ImageFont.truetype(self.font_regular, 21)
        margin, y = 100, 90
        def centered(text, font, y0, fill='black'):
            bb = d.textbbox((0,0), str(text), font=font, direction='ltr')
            d.text(((W-(bb[2]-bb[0]))/2,y0), str(text), font=font, fill=fill, direction='ltr')
        centered(title, bold, y); y += 85
        for line in lines:
            centered(line, regular, y); y += 58
        y += 25
        if table:
            headers, rows = table
            usable = W-2*margin
            if col_widths:
                widths = [int(usable*x/sum(col_widths)) for x in col_widths]
            else:
                widths = [usable//len(headers)]*len(headers)
                widths[-1] += usable-sum(widths)
            row_h = 100 if len(headers) < 12 else 78
            def draw_row(vals, yy, font, fill=(255,255,255)):
                x=margin
                for j,val in enumerate(vals):
                    ww=widths[j]
                    d.rectangle((x,yy,x+ww,yy+row_h), outline='black', width=3, fill=fill)
                    text=str(val)
                    # Keep each cell readable; shrink to fit width.
                    f=font
                    while d.textbbox((0,0),text,font=f)[2] > ww-14 and getattr(f,'size',12)>14:
                        f=ImageFont.truetype(self.font_regular, f.size-1, layout_engine=ImageFont.Layout.RAQM)
                    bb=d.textbbox((0,0),text,font=f)
                    tx=x+max(6,(ww-(bb[2]-bb[0]))/2)
                    ty=yy+max(6,(row_h-(bb[3]-bb[1]))/2-3)
                    d.text((tx,ty),text,font=f,fill='black')
                    x+=ww
            draw_row(headers,y,small,(238,238,238)); y+=row_h
            for r in rows:
                if y+row_h>H-90:
                    # Single-page reports are preferred; shrink remaining rows if needed.
                    row_h=max(42,int((H-y-90)/max(1,len(rows))))
                draw_row(r,y,tiny); y+=row_h
        out = self.data_dir / filename
        img.save(out, 'PDF', resolution=300.0)
        self.last_pdf = str(out)
        return str(out)

    def open_pdf(self, path):
        try:
            if platform == 'android':
                from jnius import autoclass
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Intent = autoclass('android.content.Intent')
                File = autoclass('java.io.File')
                FileProvider = autoclass('androidx.core.content.FileProvider')
                activity = PythonActivity.mActivity
                f = File(path)
                authority = activity.getPackageName() + '.fileprovider'
                uri = FileProvider.getUriForFile(activity, authority, f)
                intent = Intent(Intent.ACTION_VIEW)
                intent.setDataAndType(uri, 'application/pdf')
                intent.addFlags(Intent.FLAG_ACTIVITY_NO_HISTORY)
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                activity.startActivity(Intent.createChooser(intent, 'PDF खोलें'))
            else:
                import webbrowser
                webbrowser.open(Path(path).as_uri())
            self.notice(f'PDF तैयार हो गई है।\n{path}\nइसे PDF Viewer से खोलें या शेयर करें।')
        except Exception:
            self.notice(f'PDF तैयार हो गई है, लेकिन इसे अपने-आप खोलना संभव नहीं हुआ।\nफाइल स्थान:\n{path}')

    # ---------------------- पोषाहार मॉड्यूल ----------------------
    def build_poshahar(self):
        c=self.scroll_page(); c.add_widget(self.label('पोषाहार मासिक प्रगति रिपोर्ट',20,True,dp(42)))
        self.p_fields={}
        defaults={'school':DEFAULT_SCHOOL,'session':'2026-27','month':'','days':'0','openingW':'0','openingR':'0','receivedW':'0','receivedR':'0','usedW':'0','usedR':'0','beneficiaries':'0','rate':'6.78'}
        self.p_fields['school']=self.add_field(c,'विद्यालय का नाम',defaults['school'])
        self.p_fields['session']=self.add_field(c,'शैक्षणिक सत्र',defaults['session'])
        c.add_widget(self.label('माह',13,True,dp(25)))
        self.p_fields['month']=Spinner(text='माह चुनें',values=MONTHS, size_hint_y=None,height=dp(42),font_name=self.font_regular)
        c.add_widget(self.p_fields['month'])
        for key,title in [('days','माह में कार्य दिवस'),('openingW','गेहूँ प्रारंभिक शेष (किग्रा)'),('openingR','चावल प्रारंभिक शेष (किग्रा)'),('receivedW','प्राप्त गेहूँ (किग्रा)'),('receivedR','प्राप्त चावल (किग्रा)'),('usedW','उपयोग गेहूँ (किग्रा)'),('usedR','उपयोग चावल (किग्रा)'),('beneficiaries','लाभान्वित विद्यार्थी'),('rate','प्रति विद्यार्थी भोजन दर (₹)')]:
            self.p_fields[key]=self.add_field(c,title,defaults[key],input_filter='float')
        self.p_result=self.label('कुल एवं शेष राशि यहाँ दिखाई देगी।',13,False,dp(75))
        c.add_widget(self.p_result)
        self.action(c,'गणना अपडेट करें',self.poshahar_calc)
        self.action(c,'PDF रिपोर्ट बनाएं',self.poshahar_pdf,(0.10,0.48,0.32,1))
        self.action(c,'Excel रिपोर्ट बनाएं',self.poshahar_excel,(0.30,0.35,0.40,1))
        self.action(c,'डिफॉल्ट मान वापस करें',self.poshahar_reset,(0.55,0.25,0.20,1))

    def pvals(self):
        v={k:(w.text if isinstance(w,TextInput) else ('' if w.text=='माह चुनें' else w.text)) for k,w in self.p_fields.items()}
        for k in ['days','openingW','openingR','receivedW','receivedR','usedW','usedR','beneficiaries','rate']: v[k]=n(v[k])
        v['totalW']=v['openingW']+v['receivedW']; v['totalR']=v['openingR']+v['receivedR']
        v['balanceW']=v['totalW']-v['usedW']; v['balanceR']=v['totalR']-v['usedR']; v['amount']=v['beneficiaries']*v['rate']
        return v

    def poshahar_calc(self):
        v=self.pvals(); self.p_result.text=(f"कुल गेहूँ: {fmt(v['totalW'])} किग्रा | शेष: {fmt(v['balanceW'])} किग्रा\n"
            f"कुल चावल: {fmt(v['totalR'])} किग्रा | शेष: {fmt(v['balanceR'])} किग्रा\n"
            f"भोजन खर्च: ₹{fmt(v['amount'])}")
        return v

    def poshahar_pdf(self):
        v=self.poshahar_calc()
        headers=['विवरण','कार्य दिवस','प्रारंभिक शेष गेहूँ','प्रारंभिक शेष चावल','प्राप्त गेहूँ','प्राप्त चावल','कुल गेहूँ','कुल चावल','उपयोग गेहूँ','उपयोग चावल','शेष गेहूँ','शेष चावल']
        row=['माह का विवरण',fmt(v['days'],0),fmt(v['openingW']),fmt(v['openingR']),fmt(v['receivedW']),fmt(v['receivedR']),fmt(v['totalW']),fmt(v['totalR']),fmt(v['usedW']),fmt(v['usedR']),fmt(v['balanceW']),fmt(v['balanceR'])]
        path=self.make_pdf('Poshahar_Masik_Report.pdf','राष्ट्रीय पोषाहार मासिक प्रगति रिपोर्ट',[
            v['school'],f"सत्र: {v['session']}     माह: {v['month'] or '—'}",
            f"कक्षा 1 से 5 | कार्य दिवस: {int(v['days'])} | लाभान्वित विद्यार्थी: {int(v['beneficiaries'])} | भोजन खर्च: ₹{fmt(v['amount'])}",
            f"भोजन बनाने की दर: ₹{fmt(v['rate'])} प्रति विद्यार्थी"],(headers,[row]),col_widths=[1.4,0.8,1,1,1,1,1,1,1,1,1,1])
        self.open_pdf(path)

    def poshahar_excel(self):
        try:
            from openpyxl import Workbook
            v=self.poshahar_calc(); wb=Workbook(); ws=wb.active; ws.title='पोषाहार रिपोर्ट'
            ws.append([v['school']]); ws.append(['राष्ट्रीय पोषाहार मासिक प्रगति रिपोर्ट']); ws.append(['सत्र',v['session'],'माह',v['month']]);
            ws.append(['विवरण','कार्य दिवस','प्रारंभिक गेहूँ','प्रारंभिक चावल','प्राप्त गेहूँ','प्राप्त चावल','कुल गेहूँ','कुल चावल','उपयोग गेहूँ','उपयोग चावल','शेष गेहूँ','शेष चावल'])
            ws.append(['माह का विवरण',v['days'],v['openingW'],v['openingR'],v['receivedW'],v['receivedR'],v['totalW'],v['totalR'],v['usedW'],v['usedR'],v['balanceW'],v['balanceR']])
            ws.append(['लाभान्वित विद्यार्थी',v['beneficiaries'],'दर',v['rate'],'कुल खर्च',v['amount']])
            path=self.data_dir/'Poshahar_Masik_Report.xlsx'; wb.save(path); self.notice(f'Excel फाइल बन गई है:\n{path}')
        except Exception as e: self.notice(f'Excel नहीं बन सकी: {e}')

    def poshahar_reset(self):
        vals={'school':DEFAULT_SCHOOL,'session':'2026-27','days':'0','openingW':'0','openingR':'0','receivedW':'0','receivedR':'0','usedW':'0','usedR':'0','beneficiaries':'0','rate':'6.78'}
        for k,v in vals.items(): self.p_fields[k].text=v
        self.p_fields['month'].text='माह चुनें'; self.poshahar_calc()

    # ---------------------- बाल गोपाल मॉड्यूल ----------------------
    def build_milk(self):
        c=self.scroll_page(); c.add_widget(self.label('बाल गोपाल योजना – मासिक उपयोगिता प्रमाण पत्र',19,True,dp(50)))
        self.m_fields={}
        defs={'school':DEFAULT_SCHOOL,'year':'2026','students':'0','milkOpen':'0','milkReceived':'0','sugarPerStudent':'0.0084','sugarRate':'45','sugarOpen':'0','sugarReceived':'0','gasOpen':'0','gasReceived':'0','gasSpent':'0','cchOpen':'-750','cchReceived':'0','cchSpent':'0'}
        for k,title in [('school','विद्यालय का नाम')]: self.m_fields[k]=self.add_field(c,title,defs[k])
        c.add_widget(self.label('माह',13,True,dp(25)))
        self.m_fields['month']=Spinner(text=MONTHS[7],values=MONTHS,size_hint_y=None,height=dp(42),font_name=self.font_regular); c.add_widget(self.m_fields['month'])
        for k,title in [('year','वर्ष'),('students','विद्यार्थियों की संख्या'),('milkOpen','मिल्क पाउडर प्रारंभिक शेष (KG)'),('milkReceived','प्राप्त मिल्क पाउडर (KG)'),('sugarPerStudent','प्रति विद्यार्थी शक्कर (KG)'),('sugarRate','शक्कर दर (₹ प्रति KG)'),('sugarOpen','शक्कर प्रारंभिक राशि/मात्रा'),('sugarReceived','प्राप्त शक्कर राशि/मात्रा'),('gasOpen','गैस प्रारंभिक राशि (₹)'),('gasReceived','प्राप्त गैस राशि (₹)'),('gasSpent','गैस खर्च राशि (₹)'),('cchOpen','CCH प्रारंभिक राशि (₹)'),('cchReceived','प्राप्त CCH राशि (₹)'),('cchSpent','CCH खर्च राशि (₹)')]:
            self.m_fields[k]=self.add_field(c,title,defs[k],input_filter='float')
        self.m_result=self.label('',13,False,dp(150)); c.add_widget(self.m_result)
        self.action(c,'गणना करें',self.milk_calc)
        self.action(c,'माह का रिकॉर्ड सेव करें',self.milk_save,(0.10,0.48,0.32,1))
        self.action(c,'PDF बनाएं',self.milk_pdf,(0.10,0.48,0.32,1))
        self.action(c,'नया माह जोड़ें (शेष आगे लाएं)',self.milk_next)
        self.action(c,'सेव रिकॉर्ड देखें',self.milk_history)
        self.action(c,'फॉर्म साफ करें',self.milk_reset,(0.55,0.25,0.20,1))
        self.milk_calc()

    def milk_values(self):
        f=self.m_fields; students=n(f['students'].text)
        milk_open=n(f['milkOpen'].text); milk_rec=n(f['milkReceived'].text); milk_total=milk_open+milk_rec; milk_used=students*.015
        sugar_qty=students*n(f['sugarPerStudent'].text); sugar_total=n(f['sugarOpen'].text)+n(f['sugarReceived'].text); sugar_spent=sugar_qty*n(f['sugarRate'].text)
        gas_total=n(f['gasOpen'].text)+n(f['gasReceived'].text); cch_total=n(f['cchOpen'].text)+n(f['cchReceived'].text)
        return {'school':f['school'].text,'month':MONTHS.index(f['month'].text),'year':int(n(f['year'].text,2026)),'students':students,
            'milkOpen':milk_open,'milkRec':milk_rec,'milkTotal':milk_total,'milkUsed':milk_used,'milkBal':milk_total-milk_used,
            'sugarPerStudent':n(f['sugarPerStudent'].text),'sugarRate':n(f['sugarRate'].text),'sugarQty':sugar_qty,'sugarOpen':n(f['sugarOpen'].text),'sugarReceived':n(f['sugarReceived'].text),'sugarTotal':sugar_total,'sugarSpent':sugar_spent,'sugarBal':sugar_total-sugar_spent,
            'gasOpen':n(f['gasOpen'].text),'gasReceived':n(f['gasReceived'].text),'gasTotal':gas_total,'gasSpent':n(f['gasSpent'].text),'gasBal':gas_total-n(f['gasSpent'].text),
            'cchOpen':n(f['cchOpen'].text),'cchReceived':n(f['cchReceived'].text),'cchTotal':cch_total,'cchSpent':n(f['cchSpent'].text),'cchBal':cch_total-n(f['cchSpent'].text)}

    def milk_calc(self):
        v=self.milk_values(); self.m_result.text=(f"मिल्क पाउडर: कुल {fmt(v['milkTotal'],3)} KG | उपयोग {fmt(v['milkUsed'],3)} KG | शेष {fmt(v['milkBal'],3)} KG\n"
          f"शक्कर: मात्रा {fmt(v['sugarQty'],3)} | कुल {fmt(v['sugarTotal'])} | खर्च ₹{fmt(v['sugarSpent'])} | शेष {fmt(v['sugarBal'])}\n"
          f"गैस: कुल ₹{fmt(v['gasTotal'])} | खर्च ₹{fmt(v['gasSpent'])} | शेष ₹{fmt(v['gasBal'])}\n"
          f"CCH: कुल ₹{fmt(v['cchTotal'])} | खर्च ₹{fmt(v['cchSpent'])} | शेष ₹{fmt(v['cchBal'])}")
        return v

    def get_milk_records(self):
        try: return json.loads(self.records_file.read_text(encoding='utf-8'))
        except Exception: return []

    def milk_save(self):
        v=self.milk_calc(); records=self.get_milk_records(); key=(v['year'],v['month'])
        replaced=False
        for i,r in enumerate(records):
            if (r.get('year'),r.get('month'))==key: records[i]=v; replaced=True; break
        if not replaced: records.append(v)
        records.sort(key=lambda r:(r.get('year',0),r.get('month',0)))
        self.records_file.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
        self.notice('इस माह का रिकॉर्ड इस डिवाइस में सेव हो गया।')

    def milk_next(self):
        v=self.milk_calc(); f=self.m_fields; month=(v['month']+1)%12; year=v['year']+(1 if month==0 else 0)
        f['month'].text=MONTHS[month]; f['year'].text=str(year); f['students'].text='0'
        for key,value in [('milkOpen',v['milkBal']),('milkReceived',0),('sugarOpen',v['sugarBal']),('sugarReceived',0),('gasOpen',v['gasBal']),('gasReceived',0),('gasSpent',0),('cchOpen',v['cchBal']),('cchReceived',0),('cchSpent',0)]: f[key].text=str(value)
        self.milk_calc(); self.notice('नया माह खुल गया है। पिछले माह का शेष आगे आ गया है।')

    def milk_history(self):
        records=self.get_milk_records()
        if not records: self.notice('अभी कोई रिकॉर्ड सेव नहीं है।'); return
        outer=BoxLayout(orientation='vertical',padding=dp(8),spacing=dp(6))
        sc=ScrollView(); listing=BoxLayout(orientation='vertical',size_hint_y=None,spacing=dp(5)); listing.bind(minimum_height=listing.setter('height'))
        for i,r in enumerate(records):
            line=BoxLayout(size_hint_y=None,height=dp(48),spacing=dp(4))
            title=Label(text=f"{MONTHS[int(r['month'])]} {r['year']} – {int(r['students'])} विद्यार्थी",font_name=self.font_regular,color=(0,0,0,1),font_size='12sp')
            op=Button(text='खोलें',size_hint_x=None,width=dp(65),font_name=self.font_regular)
            de=Button(text='हटाएँ',size_hint_x=None,width=dp(65),font_name=self.font_regular,background_color=(0.65,0.2,0.2,1))
            op.bind(on_release=lambda *_a,idx=i,pop_ref=None: self.milk_load_saved(idx))
            de.bind(on_release=lambda *_a,idx=i: self.milk_delete_saved(idx))
            line.add_widget(title); line.add_widget(op); line.add_widget(de); listing.add_widget(line)
        sc.add_widget(listing); outer.add_widget(sc)
        close=Button(text='बंद करें',size_hint_y=None,height=dp(42),font_name=self.font_regular); outer.add_widget(close)
        pop=Popup(title='सेव किए गए रिकॉर्ड',content=outer,size_hint=(.95,.8)); close.bind(on_release=pop.dismiss); pop.open()

    def milk_load_saved(self,index):
        records=self.get_milk_records()
        if index<0 or index>=len(records): return
        r=records[index]; f=self.m_fields
        f['school'].text=r.get('school',DEFAULT_SCHOOL); f['month'].text=MONTHS[int(r.get('month',0))]; f['year'].text=str(r.get('year',2026)); f['students'].text=str(r.get('students',0))
        mapping={'milkOpen':'milkOpen','milkReceived':'milkRec','sugarPerStudent':'sugarPerStudent','sugarRate':'sugarRate','sugarOpen':'sugarOpen','sugarReceived':'sugarReceived','gasOpen':'gasOpen','gasReceived':'gasReceived','gasSpent':'gasSpent','cchOpen':'cchOpen','cchReceived':'cchReceived','cchSpent':'cchSpent'}
        for target,source in mapping.items(): f[target].text=str(r.get(source,0))
        self.milk_calc(); self.notice('पुराना रिकॉर्ड खुल गया।')

    def milk_delete_saved(self,index):
        records=self.get_milk_records()
        if 0<=index<len(records):
            records.pop(index); self.records_file.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
            self.notice('रिकॉर्ड हटा दिया गया।')

    def milk_pdf(self):
        v=self.milk_calc(); headers=['माह','विद्यार्थी','दूध प्रारंभ','दूध प्राप्त','दूध कुल','दूध उपयोग','दूध शेष','शक्कर मात्रा','शक्कर कुल','शक्कर खर्च','शक्कर शेष','गैस कुल','गैस खर्च','गैस शेष','CCH कुल','CCH खर्च','CCH शेष']
        row=[f"{MONTHS[v['month']]} {v['year']}",int(v['students']),fmt(v['milkOpen'],3),fmt(v['milkRec'],3),fmt(v['milkTotal'],3),fmt(v['milkUsed'],3),fmt(v['milkBal'],3),fmt(v['sugarQty'],3),fmt(v['sugarTotal']),fmt(v['sugarSpent']),fmt(v['sugarBal']),fmt(v['gasTotal']),fmt(v['gasSpent']),fmt(v['gasBal']),fmt(v['cchTotal']),fmt(v['cchSpent']),fmt(v['cchBal'])]
        path=self.make_pdf('Bal_Gopal_Masik_Report.pdf','बाल गोपाल योजना – मासिक उपयोगिता प्रमाण पत्र',[
            v['school'],f"माह: {MONTHS[v['month']]} {v['year']} | लाभान्वित विद्यार्थी: {int(v['students'])}",
            'मिल्क पाउडर उपयोग: 0.015 KG प्रति विद्यार्थी',f"शक्कर दर: ₹{fmt(v['sugarRate'])} प्रति KG | प्रति विद्यार्थी: {fmt(v['sugarPerStudent'],4)} KG"],(headers,[row]),col_widths=[1.2]+[1]*16)
        self.open_pdf(path)

    def milk_reset(self):
        f=self.m_fields
        for k,v in {'students':'0','milkOpen':'0','milkReceived':'0','sugarOpen':'0','sugarReceived':'0','gasOpen':'0','gasReceived':'0','gasSpent':'0','cchOpen':'-750','cchReceived':'0','cchSpent':'0'}.items(): f[k].text=v
        self.milk_calc()

    # ---------------------- उपस्थिति मॉड्यूल ----------------------
    def build_attendance(self):
        c=self.scroll_page(); c.add_widget(self.label('कार्मिकों की मासिक उपस्थिति रिपोर्ट',20,True,dp(45)))
        self.a_fields={}
        self.a_fields['heading']=self.add_field(c,'कार्यालय / विद्यालय का नाम',DEFAULT_SCHOOL)
        self.a_fields['start']=self.add_field(c,'अवधि प्रारंभ (YYYY-MM-DD)','2026-11-21')
        self.a_fields['end']=self.add_field(c,'अवधि समाप्त (YYYY-MM-DD)','2026-12-20')
        self.a_fields['count']=self.add_field(c,'कार्मिकों की संख्या','3',input_filter='int')
        self.action(c,'कार्मिक नाम के बॉक्स बनाएँ',self.attendance_build_teachers)
        self.holiday_card=Card(); self.holiday_card.add_widget(self.label('सामान्य / स्थानीय अवकाश',15,True))
        self.holiday_rows=[]; self.holiday_container=BoxLayout(orientation='vertical',spacing=dp(5),size_hint_y=None); self.holiday_container.bind(minimum_height=self.holiday_container.setter('height'))
        self.holiday_card.add_widget(self.holiday_container); self.action(self.holiday_card,'+ अन्य अवकाश जोड़ें',self.attendance_add_holiday)
        c.add_widget(self.holiday_card)
        self.teacher_card=Card(); self.teacher_card.add_widget(self.label('कार्मिक विवरण एवं व्यक्तिगत अवकाश',15,True))
        self.teacher_container=BoxLayout(orientation='vertical',spacing=dp(8),size_hint_y=None); self.teacher_container.bind(minimum_height=self.teacher_container.setter('height'))
        self.teacher_card.add_widget(self.teacher_container); c.add_widget(self.teacher_card)
        self.attendance_build_teachers()
        self.action(c,'रिपोर्ट तैयार करें और PDF बनाएं',self.attendance_pdf,(0.10,0.48,0.32,1))
        self.action(c,'ड्राफ्ट सेव करें',self.attendance_save_draft)
        self.attendance_restore_draft()

    def attendance_add_holiday(self):
        row=Card(); row.add_widget(self.label('स्थानीय अवकाश की तारीखें',12,True))
        s=self.add_field(row,'शुरुआत (YYYY-MM-DD)',''); e=self.add_field(row,'समाप्ति (YYYY-MM-DD)',''); d=self.add_field(row,'विवरण','')
        self.holiday_rows.append((s,e,d)); self.holiday_container.add_widget(row)

    def attendance_build_teachers(self):
        try: count=int(self.a_fields['count'].text)
        except: self.notice('कार्मिकों की संख्या 1 से 30 के बीच लिखें।'); return
        if count<1 or count>30: self.notice('कार्मिकों की संख्या 1 से 30 के बीच होनी चाहिए।'); return
        self.teacher_container.clear_widgets(); self.teacher_rows=[]
        defaults=['शोभाराम','चन्दा शर्मा','अमित कुमार']
        for i in range(count):
            card=Card(); card.add_widget(self.label(f'कार्मिक {i+1}',14,True))
            name=self.add_field(card,'कार्मिक का नाम',defaults[i] if i<len(defaults) else '')
            prev=self.add_field(card,'पूर्व की शेष CL','0',input_filter='float')
            leaves=BoxLayout(orientation='vertical',spacing=dp(5),size_hint_y=None); leaves.bind(minimum_height=leaves.setter('height')); card.add_widget(leaves)
            add=Button(text='+ अवकाश / प्रतिनियुक्ति जोड़ें',size_hint_y=None,height=dp(40),font_name=self.font_regular)
            leave_rows=[]
            add.bind(on_release=lambda *_args, box=leaves, rows=leave_rows: self.attendance_add_leave(box,rows))
            card.add_widget(add); self.teacher_container.add_widget(card)
            self.teacher_rows.append({'name':name,'prev':prev,'leaves':leave_rows,'_leave_box':leaves})

    def attendance_add_leave(self, box, rows):
        row=Card(); s=self.add_field(row,'शुरुआत (YYYY-MM-DD)',''); e=self.add_field(row,'समाप्ति (YYYY-MM-DD)','')
        typ=Spinner(text='CL',values=['CL','PL','1/2 CL','अन्य'],size_hint_y=None,height=dp(40),font_name=self.font_regular); row.add_widget(self.label('अवकाश का प्रकार',12,True)); row.add_widget(typ)
        detail=self.add_field(row,'अन्य का विवरण (केवल अन्य में)','')
        box.add_widget(row); rows.append({'start':s,'end':e,'type':typ,'detail':detail})

    def attendance_restore_draft(self):
        try:
            if not self.attendance_draft_file.exists(): return
            d=json.loads(self.attendance_draft_file.read_text(encoding='utf-8'))
            for k in ['heading','start','end','count']:
                if k in d: self.a_fields[k].text=str(d[k])
            self.attendance_build_teachers()
            for h in d.get('holidays',[]):
                self.attendance_add_holiday()
                for w,val in zip(self.holiday_rows[-1],h): w.text=str(val)
            for i,t in enumerate(d.get('teachers',[])[:len(self.teacher_rows)]):
                row=self.teacher_rows[i]; row['name'].text=t.get('name',''); row['prev'].text=str(t.get('prev','0'))
                for l in t.get('leaves',[]):
                    self.attendance_add_leave(self.teacher_rows[i]['_leave_box'], row['leaves'])
                    lr=row['leaves'][-1]; lr['start'].text=l.get('start',''); lr['end'].text=l.get('end',''); lr['type'].text=l.get('type','CL'); lr['detail'].text=l.get('detail','')
        except Exception:
            # Draft restoration must never prevent the app from opening.
            pass

    def attendance_save_draft(self):
        draft={'heading':self.a_fields['heading'].text,'start':self.a_fields['start'].text,'end':self.a_fields['end'].text,'count':self.a_fields['count'].text,
               'holidays':[[x.text for x in row] for row in self.holiday_rows],
               'teachers':[{'name':t['name'].text,'prev':t['prev'].text,'leaves':[{'start':l['start'].text,'end':l['end'].text,'type':l['type'].text,'detail':l['detail'].text} for l in t['leaves']]} for t in self.teacher_rows]}
        self.attendance_draft_file.write_text(json.dumps(draft,ensure_ascii=False,indent=2),encoding='utf-8'); self.notice('उपस्थिति ड्राफ्ट इस डिवाइस में सेव हो गया।')

    def attendance_pdf(self):
        try:
            start=iso_date(self.a_fields['start'].text); end=iso_date(self.a_fields['end'].text)
            if end<start: raise ValueError('अवधि समाप्ति, प्रारंभ से पहले नहीं हो सकती।')
            if not self.a_fields['heading'].text.strip(): raise ValueError('विद्यालय का नाम भरें।')
            if not self.teacher_rows: raise ValueError('कार्मिकों के नाम के बॉक्स बनाएँ।')
            days=[]; cur=start
            while cur<=end:
                days.append(cur); cur+=datetime.timedelta(days=1)
            if len(days)>62: raise ValueError('रिपोर्ट अवधि 62 दिनों से अधिक न रखें।')
            holidays=[]
            for s,e,d in self.holiday_rows:
                if not (s.text or e.text or d.text): continue
                if not s.text or not e.text or not d.text: raise ValueError('स्थानीय अवकाश में शुरुआत, समाप्ति और विवरण भरें।')
                a,b=iso_date(s.text),iso_date(e.text)
                if a>b or a<start or b>end: raise ValueError('स्थानीय अवकाश की तारीखें रिपोर्ट अवधि के भीतर सही भरें।')
                if any(not (b<h['start'] or a>h['end']) for h in holidays): raise ValueError('स्थानीय अवकाश की तारीखें आपस में overlap नहीं होनी चाहिए।')
                holidays.append({'start':a,'end':b,'detail':d.text.strip()})
            teachers=[]
            for i,t in enumerate(self.teacher_rows):
                name=t['name'].text.strip(); prev=n(t['prev'].text,-1)
                if not name or prev<0: raise ValueError(f'कार्मिक {i+1} का नाम और पूर्व CL सही भरें।')
                leaves=[]
                for l in t['leaves']:
                    if not l['start'].text and not l['end'].text: continue
                    if not l['start'].text or not l['end'].text: raise ValueError(f'कार्मिक {i+1}: दोनों तारीखें भरें।')
                    a,b=iso_date(l['start'].text),iso_date(l['end'].text); typ=l['type'].text; detail=l['detail'].text.strip()
                    if a>b or a<start or b>end: raise ValueError(f'कार्मिक {i+1}: अवकाश की तारीखें रिपोर्ट अवधि में होनी चाहिए।')
                    if any(not (b<x['start'] or a>x['end']) for x in leaves): raise ValueError(f'कार्मिक {i+1}: व्यक्तिगत अवकाश की तारीखें overlap हैं।')
                    if typ=='1/2 CL' and (a!=b or a.weekday()==6 or any(h['start']<=a<=h['end'] for h in holidays)): raise ValueError('1/2 CL एक ही कार्यदिवस पर लगाएँ; रविवार/स्थानीय अवकाश पर नहीं।')
                    if typ=='अन्य' and not detail: raise ValueError('अन्य अवकाश का विवरण लिखें।')
                    leaves.append({'start':a,'end':b,'type':typ,'detail':detail})
                teachers.append({'name':name,'prev':prev,'leaves':leaves})
            headers=['कार्मिक का नाम']+[str(d.day) for d in days]+['पूर्व CL','उपभोग CL','शेष CL']
            rows=[]
            for t in teachers:
                cells=[t['name']]; used=0
                for d in days:
                    holiday=next((h for h in holidays if h['start']<=d<=h['end']),None)
                    leave=next((l for l in t['leaves'] if l['start']<=d<=l['end']),None)
                    if leave:
                        typ=leave['type'];
                        if typ=='CL' and d.weekday()!=6 and not holiday: used+=1; val='CL'
                        elif typ=='1/2 CL': used+=.5; val='1/2 CL'
                        elif typ=='अन्य': val=leave['detail']
                        else: val=typ
                    elif holiday: val=holiday['detail']
                    elif d.weekday()==6: val='रविवार'
                    else: val='P'
                    cells.append(val)
                used=round(used,1); cells += [fmt(t['prev'],1),fmt(used,1),fmt(t['prev']-used,1)]; rows.append(cells)
            path=self.make_pdf('Attendance_Monthly_Report.pdf','मासिक उपस्थिति रिपोर्ट',[
                self.a_fields['heading'].text.strip(),f"दिनांक {start.strftime('%d-%m-%Y')} से {end.strftime('%d-%m-%Y')} तक"],(headers,rows),col_widths=[4]+[1]*len(days)+[1.2,1.2,1.2])
            self.open_pdf(path)
        except Exception as e: self.notice(str(e),'रिपोर्ट नहीं बन सकी')


if __name__ == '__main__':
    SchoolHelpApp().run()
