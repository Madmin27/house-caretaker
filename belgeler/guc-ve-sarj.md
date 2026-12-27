# Güç ve şarj hesabı

Tüketimler tahmindir; parçalar gelince ölçülecek. Robot kütlesi ~1,9 kg varsayıldı.

| Durum | Tüketim |
|---|---|
| Gezinme, sert zemin | ~15 W |
| Gezinme, ince halı | ~18 W |
| Nöbet (duruyor, dinliyor) | ~4 W |
| Tepe (motorlar kilitli, servolar yüklü) | ~84 W, 7,5 A |

## Seçim: LiFePO4 4S, 26650 hücre, 3,2 Ah (12,8 V, 41 Wh)

- Boyut ~104 x 65 x 27 mm (4 hücre yan yana), ~350 g + koruma kartı
- Kullanılabilir %80 ile: gezinme ~2,2 saat, halı ~1,8 saat, nöbet ~8 saat
- Koruma kartı (BMS) 4S LiFePO4, en az 10 A; sigorta 10 A
- LiPo'ya göre ağır, ama ısıl olarak daha kararlı; gözetimsiz istasyon şarjı hedefi için seçildi
- Dolu paket 14,6 V olabilir: TB6612FNG yerine gerilim payı olan iki DRV8871 sürücü kullanılacak
- Yetmezse 3S2P Li-ion 5,2 Ah (58 Wh, gezinme ~3 saat)

## Roborock istasyonundan şarj

- İstasyon etiketi modele göre 20 V, 1,2 A veya 1,8 A. Etiket okunacak.
- Robotta 20 V giriş, 14,4-14,6 V / 1,0 A LiFePO4 şarj devresi: istasyondan ~20 W, ~1,0 A. Süre ~3,5 saat.
- İstasyon çıkışı bataryaya doğrudan bağlanmaz.
- Açık soru: robot yokken uçlarda ~4,2 V ölçülmüş örnek var; 20 V'u neyin açtığı doğrulanmadı.
- Ölçülecek: etiket, boşta uç gerilimi, süpürge üstündeyken uç gerilimi, uçların aralığı ve yerden yüksekliği.
- Süpürge ile aynı istasyon aynı anda kullanılamaz.
- İstasyonun içi açılmaz (şebeke gerilimi).
