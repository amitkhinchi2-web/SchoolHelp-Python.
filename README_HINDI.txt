विद्यालय प्रबंधन पोर्टल – Python/Kivy संस्करण
============================================

इस प्रोजेक्ट में आपके तीन HTML मॉड्यूल के मुख्य कार्य Python + Kivy में दोबारा बनाए गए हैं:
1. कार्मिक मासिक उपस्थिति रिपोर्ट
2. पोषाहार मासिक रिपोर्ट
3. बाल गोपाल योजना मासिक उपयोगिता रिपोर्ट

PDF व्यवस्था:
- PDF Python/Pillow से सीधे बनाई जाती है।
- Android WebView के window.print() या Android PrintManager पर निर्भरता नहीं है।
- PDF A4 Landscape आकार में बनाई जाती है।
- हिन्दी फ़ॉन्ट Noto Sans Devanagari शामिल है।
- Android पर PDF खोलने के लिए FileProvider configuration शामिल है।
- PDF ऐप के private storage में सेव होती है और PDF viewer chooser से खोली जाती है।

डेटा:
- बाल गोपाल के रिकॉर्ड JSON में सेव होते हैं; सेव रिकॉर्ड खोलने/हटाने की सुविधा है।
- उपस्थिति का ड्राफ्ट JSON में सेव और ऐप दोबारा खोलने पर restore होता है।
- पोषाहार रिपोर्ट Excel (.xlsx) में भी बनती है।

कंप्यूटर पर चलाने के लिए:
  pip install -r requirements.txt
  python main.py

Android APK बनाने के लिए (Linux/WSL पर):
  pip install buildozer
  buildozer android debug

मुख्य फाइलें:
- main.py : पूरा Python/Kivy ऐप
- assets/*.ttf : हिन्दी फ़ॉन्ट
- buildozer.spec : Android build settings
- extra_manifest.xml और res/xml/file_paths.xml : PDF FileProvider

महत्वपूर्ण सीमाएँ और परीक्षण:
- इस वातावरण में Kivy/Android SDK/Buildozer उपलब्ध नहीं थे; इसलिए APK compile या वास्तविक Android फोन पर परीक्षण नहीं किया गया।
- उपस्थिति की CL/PL/1/2 CL/अन्य, रविवार, स्थानीय अवकाश और CL balance गणना शामिल है। PDF में हर तारीख का अलग कॉलम है; मूल HTML की merged-cell styling हूबहू नहीं है।
- HTML के Chrome UI को Kivy के native Python UI में फिर से बनाया गया है, इसलिए स्क्रीन का रूप समान नहीं होगा, लेकिन तीन मॉड्यूल की मुख्य कार्य-प्रक्रिया रखी गई है।
- APK बनाने के बाद Android पर PDF खोलना, फ़ॉन्ट, स्क्रीन आकार और डेटा सेव रहने की जाँच करना आवश्यक है।
