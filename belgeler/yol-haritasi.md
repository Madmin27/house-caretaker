# Yol haritası

Hedef: evi gezen, dinleyen, bakan ve bir terslikte telefona haber veren robot.

| Görev | Nasıl algılanır | Nerede |
|---|---|---|
| Bebek ağlaması | Telefon mikrofonu, internetsiz ses tanıma | Robot |
| Duman alarmının ötmesi | Telefon mikrofonu, alarm sesini tanıma | Robot |
| Duman, yangın | Belgeli duman dedektörü; robot gidip kamerayla bakar | Tavan + robot |
| Ocakta unutulan yemek | Ocağı gören sabit sıcaklık sensörü ve süre; robot teyit eder | Mutfak + robot |
| Su kaçağı | Yere konan su sensörü (makine altı, lavabo altı) | Sabit nokta + robot |

## Kurallar

1. Robot can güvenliği cihazı değildir. Belgeli duman, gaz ve karbonmonoksit dedektörünün, bebeğin yanındaki yetişkinin ve bebek telsizinin yerini almaz.
2. Sabit sensörler robot kapalıyken de tek başına alarm verir.
3. Alarm kararı internete bağlı olmaz. İnternet yalnızca uzaktan bildirim içindir.
4. Kamera ve ses kaydı varsayılan olarak evden çıkmaz. Buluta giden her şey ayrı ayrı açılır.
5. Sessizlik "her şey yolunda" sayılmaz: robot veya sensör susarsa bu da bildirilir.

## Sıra

1. Yürüyen ve konuşan robot: gövde, kart yazılımı, Türkçe uygulama
2. Engel ve merdivende durma
3. Bebek ağlaması ve alarm sesi tanıma, telefona bildirim
4. Sabit sensörler: su, ocak sıcaklığı
5. Şarj istasyonu ve kendi kendine dönme
6. Tepede dönen kamera (sağ-sol ve yukarı-aşağı, 2 servo): robot durduğu yerde etrafa bakar
7. Evi tanıma, "mutfağa git bak"

## Tasarıma etkisi

Sürekli nöbet için şarj istasyonu gerekir. v0.2'deki çıplak LiPo gözetimsiz şarja uygun değildir;
5. adımdan önce batarya kimyası, koruma devresi ve şarj düzeni yeniden seçilecek.

Dönen kamera için v0.2'de parça değişmez: kaputun arkasındaki 40 x 14 mm aralıklı 4 vida deliğine
bir direk takılır. Direk telefonun üstünden bakacak boyda ve hafif olmalı; ağırlık yukarı çıktıkça
devrilme payı azalır, yeniden hesaplanacak.
