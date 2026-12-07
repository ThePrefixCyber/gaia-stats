'use strict';
// BGS vectors and rendering references: docs/boardgamers-explorer-icons.md.
const gaiaExplorerIcons = (() => {
const vectors = {
 fed:`<svg viewBox="0 0 636 739" fill="none"> <path d="M318.2 3.89999L6.79999 179.3V255.5V555.9L318.2 731.3L629.6 555.9V255.5V179.3L318.2 3.89999ZM595 268V535L318.2 690.9L41.5 535V268V200.3L318.2 44.4L595 200.3V268Z" fill="#AEAEAE" stroke="black" stroke-width="12" stroke-miterlimit="10"/> <path d="M318.2 354.4C354.6 354.4 384.2 324.9 384.2 288.4C384.2 281.3 383.1 274.4 381 268C372.4 241.5 347.5 222.4 318.2 222.4C288.9 222.4 264 241.5 255.4 268C253.3 274.4 252.2 281.3 252.2 288.4C252.2 324.8 281.8 354.4 318.2 354.4Z" fill="green" stroke="black" stroke-width="12" stroke-miterlimit="10"/> <path d="M41.5 200.3V268H255.5C264.1 241.5 289 222.4 318.3 222.4C347.6 222.4 372.5 241.5 381.1 268H595.1V200.3L318.2 44.4L41.5 200.3Z" fill="#FFD700" stroke="black" stroke-width="12" stroke-miterlimit="10"/> <path d="M384.2 288.4C384.2 324.9 354.6 354.4 318.2 354.4C281.8 354.4 252.2 324.9 252.2 288.4C252.2 281.3 253.3 274.4 255.4 268H41.4V535L318.1 690.9L595 535V268H381C383.1 274.4 384.2 281.3 384.2 288.4Z" fill="#34c759" stroke="black" stroke-width="12" stroke-miterlimit="10"/> </svg>`,
 grayFed:`<svg viewBox="0 0 636 739" fill="none"> <path d="M318.2 3.89999L6.79999 179.3V255.5V555.9L318.2 731.3L629.6 555.9V255.5V179.3L318.2 3.89999ZM595 268V535L318.2 690.9L41.5 535V268V200.3L318.2 44.4L595 200.3V268Z" fill="#AEAEAE" stroke="black" stroke-width="12" stroke-miterlimit="10"/> <path d="M318.2 354.4C354.6 354.4 384.2 324.9 384.2 288.4C384.2 281.3 383.1 274.4 381 268C372.4 241.5 347.5 222.4 318.2 222.4C288.9 222.4 264 241.5 255.4 268C253.3 274.4 252.2 281.3 252.2 288.4C252.2 324.8 281.8 354.4 318.2 354.4Z" fill="#FF0000" stroke="black" stroke-width="12" stroke-miterlimit="10"/> <path d="M41.5 200.3V268H255.5C264.1 241.5 289 222.4 318.3 222.4C347.6 222.4 372.5 241.5 381.1 268H595.1V200.3L318.2 44.4L41.5 200.3Z" fill="#FFD700" stroke="black" stroke-width="12" stroke-miterlimit="10"/> <path d="M384.2 288.4C384.2 324.9 354.6 354.4 318.2 354.4C281.8 354.4 252.2 324.9 252.2 288.4C252.2 281.3 253.3 274.4 255.4 268H41.4V535L318.1 690.9L595 535V268H381C383.1 274.4 384.2 281.3 384.2 288.4Z" fill="#AEAEB2" stroke="black" stroke-width="12" stroke-miterlimit="10"/> </svg>`,
 planetType:`<svg viewBox="0 0 168 167" fill="none"> <path d="M84.2153 83.1846L25.6217 24.8217C41.7696 8.67389 61.3777 0.599976 84.2153 0.599976V83.1846Z" fill="#0a0" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1847H1.39999C1.39999 60.347 9.47391 40.7389 25.6218 24.5911L84.2153 83.1847Z" fill="#F8FFF5" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1848L25.6218 141.778C9.47391 125.631 1.39999 106.022 1.39999 83.1848H84.2153Z" fill="#808080" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1848V166C61.3777 166 41.7696 157.926 25.6217 141.778L84.2153 83.1848Z" fill="#6f5a3e" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1848L142.809 141.778C126.661 157.926 107.053 166 84.2153 166V83.1848Z" fill="#F2FF00" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1848H167.031C167.031 106.022 158.957 125.631 142.809 141.778L84.2153 83.1848Z" fill="#ffa135" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1847L142.809 24.5911C158.957 40.7389 167.031 60.347 167.031 83.1847H84.2153Z" fill="#FF160A" stroke="black" stroke-miterlimit="10"/> <path d="M84.2153 83.1846V0.599976C107.053 0.599976 126.661 8.67389 142.809 24.8217L84.2153 83.1846Z" fill="#2080f0" stroke="black" stroke-miterlimit="10"/> <path d="M84.2154 132.782C111.607 132.782 133.812 110.576 133.812 83.1847C133.812 55.7931 111.607 33.5878 84.2154 33.5878C56.8237 33.5878 34.6184 55.7931 34.6184 83.1847C34.6184 110.576 56.8237 132.782 84.2154 132.782Z" fill="url(#paint0_radial)" stroke="black" stroke-miterlimit="10"/> <defs> <radialGradient id="paint0_radial" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(88.8654 65.0644) rotate(-149.999) scale(49.692 44.7228)"> <stop stop-color="white"/> <stop offset="0.0860613" stop-color="#F7F7F7"/> <stop offset="0.218" stop-color="#E2E2E2"/> <stop offset="0.3793" stop-color="#BFBFBF"/> <stop offset="0.564" stop-color="#8E8E8E"/> <stop offset="0.7683" stop-color="#505050"/> <stop offset="0.9861" stop-color="#050505"/> <stop offset="1"/> </radialGradient> </defs> </svg>`,
 sector:`<svg viewBox="0 0 430 458" fill="none"> <path d="M392.7 185.7L417.7 142.4L391.3 96.6H341.3L316.3 53.3H266.3L241.3 10H188.4L163.4 53.3H113.4L88.4 96.6H38.4L12 142.4L37 185.7L12 229L37 272.3L12 315.6L38.4 361.4H88.4L113.4 404.7H163.4L188.4 448H241.3L266.3 404.7H316.3L341.3 361.4H391.3L417.7 315.6L392.7 272.3L417.7 229L392.7 185.7ZM388.3 101.6L411.9 142.4L388.3 183.2H341.2L317.6 142.4L341.2 101.6H388.3ZM191.3 183.2L167.7 142.4L191.3 101.6H238.4L262 142.4L238.4 183.2H191.3ZM262 229L238.4 269.8H191.3L167.7 229L191.3 188.2H238.4L262 229ZM187 185.7L163.4 226.5H116.3L92.7 185.7L116.3 144.9H163.4L187 185.7ZM163.4 231.5L187 272.3L163.4 313.1H116.3L92.7 272.3L116.3 231.5H163.4ZM191.3 274.8H238.4L262 315.6L238.4 356.4H191.3L167.7 315.6L191.3 274.8ZM242.6 272.3L266.2 231.5H313.3L336.9 272.3L313.3 313.1H266.2L242.6 272.3ZM266.2 226.5L242.6 185.7L266.2 144.9H313.3L336.9 185.7L313.4 226.5H266.2ZM313.3 58.3L336.9 99.1L313.3 139.9H266.2L242.6 99.1L266.2 58.3H313.3ZM191.3 15H238.4L262 55.8L238.4 96.6H191.3L167.7 55.8L191.3 15ZM116.3 58.3H163.4L187 99.1L163.4 139.9H116.3L92.7 99.1L116.3 58.3ZM17.6 142.4L41.2 101.6H88.3L111.9 142.4L88.3 183.2H41.2L17.6 142.4ZM17.6 229L41.2 188.2H88.3L111.9 229L88.3 269.8H41.2L17.6 229ZM88.3 356.4H41.2L17.6 315.6L41.2 274.8H88.3L111.9 315.6L88.3 356.4ZM116.3 399.7L92.7 358.9L116.3 318.1H163.4L187 358.9L163.4 399.7H116.3ZM238.4 443H191.3L167.7 402.2L191.3 361.4H238.4L262 402.2L238.4 443ZM313.4 399.7H266.3L242.7 358.9L266.3 318.1H313.4L337 358.9L313.4 399.7ZM412 315.6L388.4 356.4H341.3L317.7 315.6L341.3 274.8H388.4L412 315.6ZM388.3 269.8H341.2L317.6 229L341.2 188.2H388.3L411.9 229L388.3 269.8Z" fill="black" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M412 315.6L388.4 356.4H341.3L317.7 315.6L341.3 274.8H388.4L412 315.6Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M337 358.9L313.4 399.7H266.3L242.7 358.9L266.3 318.1H313.4L337 358.9Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M262 402.2L238.4 443H191.3L167.7 402.2L191.3 361.4H238.4L262 402.2Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M187 358.9L163.4 399.7H116.3L92.7 358.9L116.3 318.1H163.4L187 358.9Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M111.9 315.6L88.3 356.4H41.2L17.6 315.6L41.2 274.8H88.3L111.9 315.6Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M111.9 229L88.3 269.8H41.2L17.6 229L41.2 188.2H88.3L111.9 229Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M187 272.3L163.4 313.1H116.3L92.7 272.3L116.3 231.5H163.4L187 272.3Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M262 315.6L238.4 356.4H191.3L167.7 315.6L191.3 274.8H238.4L262 315.6Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M336.9 272.3L313.3 313.1H266.2L242.6 272.3L266.2 231.5H313.3L336.9 272.3Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M411.9 229L388.3 269.8H341.2L317.6 229L341.2 188.2H388.3L411.9 229Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M411.9 142.4L388.3 183.2H341.2L317.6 142.4L341.2 101.6H388.3L411.9 142.4Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M336.9 185.7L313.4 226.5H266.2L242.6 185.7L266.2 144.9H313.3L336.9 185.7Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M262 229L238.4 269.8H191.3L167.7 229L191.3 188.2H238.4L262 229Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M187 185.7L163.4 226.5H116.3L92.7 185.7L116.3 144.9H163.4L187 185.7Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M111.9 142.4L88.3 183.2H41.2L17.6 142.4L41.2 101.6H88.3L111.9 142.4Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M262 142.4L238.4 183.2H191.3L167.7 142.4L191.3 101.6H238.4L262 142.4Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M187 99.1001L163.4 139.9H116.3L92.7 99.1001L116.3 58.3H163.4L187 99.1001Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M336.9 99.1001L313.3 139.9H266.2L242.6 99.1001L266.2 58.3H313.3L336.9 99.1001Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> <path d="M262 55.8L238.4 96.6H191.3L167.7 55.8L191.3 15H238.4L262 55.8Z" fill="white" stroke="#231F20" stroke-width="10" stroke-miterlimit="10"/> </svg>`,
 qic:`<svg viewBox="0 0 251 243" fill="none"> <path d="M136.8 21.2L43.1001 48.9L43.2001 167.2L135.2 210.3L228.8 174V55.7L136.8 21.2Z" fill="#00AF2D" stroke="#111" stroke-width="20" stroke-miterlimit="10"/> <path d="M135.2 210.3L43.2001 167.2L43.1001 48.8999L135.1 83.4999L135.2 210.3Z" fill="#00913E"/> <path d="M135.1 83.5L43.1001 48.9L136.8 21.2L228.8 55.7L135.1 83.5Z" fill="#32D639"/> <path d="M228.8 55.7V174L135.2 210.3L135.1 83.5L228.8 55.7Z" fill="#00AF2D"/> </svg>`,
 vp:`<svg viewBox="0 0 429 429" fill="none"> <path d="M418.4 183.6V245.2C418.4 251.3 414.5 256.7 408.7 258.6L383.9 266.6C379.9 267.9 376.6 270.9 375.1 274.9C373.7 278.6 372.2 282.3 370.5 285.8C368.7 289.8 368.9 294.3 370.9 298.2L382.8 320.5C385.9 326.1 384.9 332.8 380.5 337.2L336.9 380.7C332.6 385 326 386.1 320.5 383.3L297.4 371.4C293.6 369.5 289.1 369.3 285.3 371.1C281.7 372.7 278.1 374.2 274.3 375.6C270.2 377.1 267.1 380.5 265.9 384.6L258.5 408.7C256.7 414.6 251.2 418.6 245.1 418.6H183.5C177.4 418.6 172 414.7 170.1 408.8L162.1 384.1C160.8 380.1 157.7 376.8 153.8 375.3C150.1 373.9 146.4 372.4 142.9 370.7C138.9 368.9 134.4 369.1 130.5 371.1L108.2 383C102.7 385.9 96 384.9 91.7 380.5L48.1 336.9C43.8 332.6 42.7 326 45.5 320.5L57.4 297.3C59.4 293.4 59.4 288.9 57.6 285C56.1 281.7 54.7 278.4 53.4 275C51.9 271 48.6 267.8 44.5 266.5L19.7 258.5C13.9 256.6 10 251.2 10 245.1V183.5C10 177.3 14 171.9 19.9 170.1L44 162.7C48.1 161.4 51.5 158.3 53 154.3C54.4 150.6 55.9 146.9 57.5 143.3C59.3 139.4 59.1 135 57.2 131.2L45.3 108C42.5 102.6 43.6 96 47.9 91.6L91.5 48.1C95.9 43.7 102.6 42.7 108 45.6L130.3 57.5C134.1 59.5 138.7 59.7 142.7 57.9C146.3 56.3 149.9 54.7 153.6 53.3C157.6 51.8 160.6 48.5 161.9 44.5L169.9 19.8C171.8 14 177.2 10 183.3 10H244.9C251.1 10 256.5 14 258.3 19.9L265.9 44.4C267.2 48.5 270.3 51.9 274.3 53.4C278 54.8 281.7 56.3 285.3 57.9C289.2 59.7 293.6 59.5 297.4 57.6L320.6 45.7C326 42.9 332.6 44 336.9 48.3L380.4 91.8C384.8 96.2 385.8 102.9 382.9 108.3L371 130.6C369 134.4 368.8 139 370.6 142.9C372.3 146.7 373.9 150.5 375.4 154.4C376.9 158.5 380.3 161.6 384.4 162.8L408.5 170.2C414.4 172 418.4 177.5 418.4 183.6Z" fill="#248A3D" stroke="#010101" stroke-width="20" stroke-miterlimit="10" /> </svg>`,
 charge:`<svg viewBox="0 0 345 133" fill="none"> <path d="M76.5 68.2C68.7001 74.5 64.5 78.9 57.4001 87C52.7001 93.6 49.1001 98.1 44.9001 103.6C35.8001 98.2 25 91.8 15.8 86.6C50 38.9 72.7 25.2 112.1 12.9C133.1 6.30003 155.4 3.80003 177.3 5.80003C210.8 8.70003 243.4 21.9 269.4 43.4C271.5 45 271.1 45.6 272.8 44C279.7 37.1 286.6 30.3 293.4 23.3C305.3 56.5 316.4 90.1 328.3 123.3L328.6 124.3C326 123.2 323 122.5 320.3 121.6C294.1 111.8 258 100.8 227 89.7C234.3 82.6 241.4 75.2 248.8 68.1C246.7 65.8 244.8 64.4 241.6 62.2C238.1 59.8 235.4 58.1 231.7 55.8C218 47.7 210.5 44 187.2 39.4C171 35.5 143.1 36.8 122.2 43.2C109.8 47.4 104.9 48.3 86.9 60.5" fill="#A352F9"/> <path d="M225.1 90.4L249 67.9C185 16.6 93 30.2 44.7 103.2L16 86.2C81.3 -13.1 203.7 -12.8 271.3 45.1L293.8 21.7L328.1 124.7L225.1 90.4Z" stroke="black" stroke-width="10" stroke-miterlimit="10"/> </svg>`,
 step:`<svg viewBox="0 0 308 325" fill="none"> <path d="M101.81 91.3201C170.44 60.9501 239.22 30.8901 307.75 0.310059C307.79 2.90006 306.85 5.30006 305.94 7.68006C279.27 83.8701 252.91 160.17 226.23 236.36C221.55 233.27 218.13 228.72 213.82 225.18C207.93 220.15 202.78 214.3 196.83 209.36C190.29 214.62 185.28 221.61 178.72 226.9C175.59 229.34 172.9 232.29 170.1 235.1C153.15 253.13 135.45 270.45 118.01 288.03C107.42 299.4 96.32 310.28 85.49 321.43C83.8 322.88 81.43 325.93 79.17 323.62C54.3 301.86 29.25 280.29 4.29 258.62C2.89 257.09 -0.320001 256.1 0.669999 253.53C2.94 249.63 6.66 246.95 9.76 243.77C30.14 222.48 51.29 201.95 71.89 180.89C80.76 171.44 89.94 162.29 99.03 153.06C101.07 151.03 102.38 148.43 104.24 146.24C107.39 142.32 111.39 139.18 114.63 135.32C114.79 134.22 115.19 132.71 114.18 131.88C109.35 127.36 104.71 122.64 99.78 118.22C93.3 112.61 87.52 106.25 80.9 100.8C87.62 97.1301 94.88 94.5601 101.81 91.3201Z" fill="white" stroke="black" stroke-width="20" /> </svg>`,
 flatHex:`<svg viewBox="-3 -3 325 159" fill="none"> <path d="M76.72 0H245.24C271 25.18 296.17 51 322 76.11V77.15C296.46 102.3 271.29 127.82 245.79 153H76.13C50.76 127.65 25.31 102.37 0 76.96V76.39C25.57 50.93 51.07 25.38 76.72 0Z" fill="black" stroke="#ddddff" stroke-width="15" /> </svg>`,
 rangeArrow:`<svg viewBox="0 0 164 285" fill="none"> <path d="M88.9 284.7L0.400024 278.2L54 137.6L22.1 137.5L132.7 0L164 140.6L132 139.3L88.9 284.7Z" fill="white" stroke="black" stroke-width="20" /> </svg>`,
 tech:`<svg viewBox="0 0 211 155" fill="none"> <path d="M120.7 34.1001V3.30005H3.30005V120.7H90.3V34.1001H120.7Z" fill="#6888FA" stroke="#010101" stroke-width="6" stroke-miterlimit="10"/> <path d="M90.3 120.7V151.4H207.7V34.1001H90.3V120.7Z" fill="#F2F2F7" stroke="#010101" stroke-width="6" stroke-miterlimit="10"/> </svg>`,
 mine:`<svg viewBox="0 0 400 463" fill="none"> <path d="M187.698 263.636V456.017L3 341.204V169.522L80.8579 108.141L187.698 263.636Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/> <path d="M395.724 136.361V300.164L187.698 456.017V263.636L395.724 136.361Z" fill="#E5E5EA" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/> <path d="M395.724 136.361L187.698 263.636L80.8579 108.141L304.771 4L395.724 136.361Z" fill="#F2F2F7" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/> </svg>`,
 station:`<svg viewBox="0 0 504 667" fill="none"> <path d="M184 432.6V663.1L14.6 542.2L3.29999 336L184 432.6Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M184 432.5V432.6L3.29999 336L184 432.5Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M500.9 119.8L492.7 424.4L342.4 542L184 663.1V432.6L362.3 335V181.1L440.9 43.9001L500.9 119.8Z" fill="#E5E5EA" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M362.3 181.1V335V181.2V181.1Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M362.3 181.1V181.2V335L179.2 262.3V123.7L362.3 180.5V181.1Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M362.3 181.1V335V181.2V181.1Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M184 432.6V432.5L3.29999 336L179.2 262.3L362.3 335L184 432.6Z" fill="#F2F2F7" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M184 432.5V432.6L3.29999 336L184 432.5Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M440.9 43.9L362.3 180.5L179.2 123.7L255.7 3.30005L440.9 43.9Z" fill="#F2F2F7" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> </svg>`,
 lab:`<svg viewBox="0 0 511 522" fill="none"> <path d="M506 331.328C506 351.779 504.52 371.738 501.756 391.205C500.275 401.726 495.34 411.46 487.839 419.03C427.534 479.989 345.712 517.45 255.5 517.45C165.288 517.45 83.3676 479.989 23.1608 419.03C15.5609 411.263 10.6259 401.332 9.14539 390.615C6.48049 371.443 5 351.582 5 331.426C5 151.105 117.123 5.00005 255.5 5.00005C393.877 4.90173 506 151.007 506 331.328Z" fill="url(#paint0_linear)" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/> <defs> <linearGradient id="paint0_linear" x1="336" y1="149.153" x2="39.0306" y2="438.797" gradientUnits="userSpaceOnUse"> <stop stop-color="#F2F2F7"/> <stop offset="1" stop-color="#B6B6B6"/> </linearGradient> </defs> </svg>`,
 institute:`<svg viewBox="0 0 678 651" fill="none"> <path d="M672.8 368L392.4 645.2L351.2 5L672.8 368Z" fill="#E5E5EA" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M392.4 645.2L5 408.1L351.2 5L392.4 645.2Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> </svg>`,
 academy:`<svg viewBox="0 0 641 771" fill="none"> <path d="M634.207 409.591V410.174C632.023 441.652 618.19 470.216 596.591 488.141L560.794 517.87C431.563 301.457 324.173 290.527 255.978 312.97C282.673 129.638 371.983 -3.99893 468.087 5.4737C574.263 15.675 648.647 196.675 634.207 409.591Z" fill="url(#paint0_linear)" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M560.794 517.87L324.052 716.358L264.229 766.49C260.589 725.977 251.973 681.82 238.383 636.934C193.849 489.307 111.699 389.771 54.9102 414.546L255.856 312.97C324.173 290.527 431.563 301.457 560.794 517.87Z" fill="url(#paint1_linear)" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <path d="M264.229 766.344L9.04196 614.782C-3.33515 514.081 12.925 432.908 54.9101 414.546C111.699 389.771 193.728 489.306 238.383 636.788C251.973 681.674 260.467 725.976 264.229 766.344Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/> <defs> <linearGradient id="paint0_linear" x1="460" y1="229" x2="514.62" y2="403.567" gradientUnits="userSpaceOnUse"> <stop stop-color="#F2F2F7"/> <stop offset="1" stop-color="#D1D1D6"/> </linearGradient> <linearGradient id="paint1_linear" x1="326" y1="417" x2="468" y2="573" gradientUnits="userSpaceOnUse"> <stop stop-color="#F2F2F7"/> <stop offset="1" stop-color="#D1D1D6"/> </linearGradient> </defs> </svg>`,
};
const shipMotifs = {
 twilight: ["#723875", `<g fill="none" stroke="#fff9ff" stroke-linecap="round"><path         d="M -7,5 C -9,-1 -5,-8 1,-8 C 7,-8 9,-2 7,3 C 5,8 -1,8 -4,4 C -7,0 -3,-5 1,-5 C 5,-5 7,-1 5,2 C 3,5 -1,5 -2,2 C -4,-1 -1,-3 1,-2 C 3,-1 2,2 0,1"         stroke-width="1.25"       /><path         d="M -7,5 L -4,2 M -8,1 L -5,0 M -7,-3 L -4,-2 M -4,-6 L -2,-4 M 0,-8 L 1,-5 M 4,-7 L 3,-4 M 7,-4 L 5,-2 M 8,0 L 6,0 M 6,5 L 4,3 M 2,7 L 1,4 M -2,6 L -1,3"         stroke-width="0.75"       /></g>`],
 eclipse: ["#dfbd58", `<g fill="#493619" transform="rotate(-35)"><circle r="4.6" /><ellipse rx="8" ry="2.8" fill="none" stroke="#493619" stroke-width="1.35" /><path d="M -7,0 Q 0,3.5 7,0" fill="none" stroke="#dfbd58" stroke-width="0.9" /></g>`],
 tfmars: ["#cedbd8", `<g fill="#294947"><path d="M -7,5 C -6,-1 -1,-4 7,-7 C 3,-2 0,1 -7,5 Z" /><path d="M -5,7 C -4,3 0,1 6,-2 C 3,3 0,6 -5,7 Z" /></g>`],
 rebellion: ["#d8d1c5", `<g fill="#302c2a"><path         d="M -3.1,-8.5 Q -4.4,-8.1 -4.8,-6.5 L -6,4.7 L -3,7.4 L 0,8.4 L 3,7.4 L 6,4.7 L 4.8,-6.5 Q 4.4,-8.1 3.1,-8.5 L 3.6,-3.9 L 4.2,3.6 L 2,5.8 L 0,6.5 L -2,5.8 L -4.2,3.6 L -3.6,-3.9 Z"       /><path d="M -2.4,-4.6 L -3.2,-0.8 L -1.8,0.7 H 1.8 L 3.2,-0.8 L 2.4,-4.6 L 1.4,-2.5 L 0,-1.6 L -1.4,-2.5 Z" /><path d="M -3.4,0.3 L -1.8,1.8 H 1.8 L 3.4,0.3 L 3.6,3.4 L 1.6,5 H -1.6 L -3.6,3.4 Z" /><path d="M 0,6.3 V 8.5" fill="none" stroke="#d8d1c5" stroke-width="0.6" /></g>`],
};
const techAliases = {"1q_1o":"tech1","k_per_terra":"tech2","4pip":"tech3","7vp":"tech4","1o_1pw":"tech5","1k_1c":"tech6","3vp_per_gaia_place":"tech7","4c":"tech8","4pw":"tech9","3vp_per_fed_pass":"advtech1","2vp_per_tech_bump":"advtech2","1qic_5c_action":"advtech3","2vp_per_mine":"advtech4","3vp_per_rl_pass":"advtech5","1o_per_sector":"advtech6","1vp_per_terra_pass":"advtech7","2vp_per_gaia":"advtech8","4vp_per_ts":"advtech9","2vp_per_sector":"advtech10","3o_action":"advtech11","5vp_per_fed":"advtech12","3k_action":"advtech13","3vp_per_mine_place":"advtech14","3vp_per_ts_place":"advtech15"};
const ns='http://www.w3.org/2000/svg';
const has=(object,key)=>Object.hasOwn(object,key);
const neutral='#f8fff5';
const colors = new Map([
 ['#2080f0',['terrans','lantids']], ['#f2ff00',['xenos','gleens']],
 ['#704100',['taklons','ambas']], ['#ff160a',['hadschhallas','ivits']],
 ['#ff9500',['geodens','baltaks']], ['#808080',['firaks','bescods']],
 [neutral,['itars','nevlas']], ['#ff66b3',['tinkeroids','darkanians']],
 ['#30d5c8',['moweyds','spacegiants']]
].flatMap(([color,ids])=>ids.map(id=>[id,color])));
const factionKey=value=>String(value||'').toLowerCase().replace(/[^a-z]/g,'');
const buildingKeys=['mine','station','lab','institute','ac1','ac2'];
const buildingNames=['Mine','Trading station','Research lab','Planetary institute','Academy 1 · Knowledge','Academy 2'];
const research=[
 ['Terraforming','#856443','step'], ['Navigation','#516372','range'],
 ['Artificial Intelligence','#508344','q'], ['Gaia Project','#a5589c','g'],
 ['Economy','#ffd700','c'], ['Science','#79b9f8','k']
];
const shipNames={twilight:'Twilight',eclipse:'Eclipse',tfmars:'T F Mars',rebellion:'Rebellion'};
const none={
 buildings:'No structures',basic:'No standard tech tiles',advanced:'No advanced tech tiles',
 tracks:'All research tracks at level 0',ships:'No ships explored',federations:'No federation tokens'
};
// Compact effect layouts follow BGS's TechContent: corner reward for a
// conditional tile, white + for income, orange octagon for actions, red PASS strip.
// Each entry [condition, operator, rewards] uses the engine's known tile identity.
const techSpecs={
 tech1:['','',['o','q']], tech2:['planetType','>',['k']],
 tech3:['powerBuildings','',['4t']], tech4:['','',['7vp']],
 tech5:['','+',['o','pw']], tech6:['','+',['k','c']],
 tech7:['gaiaMine','>>',['3vp']], tech8:['','+',['4c']],
 tech9:['','=>',['4pw']],
 'ship-tech-range':['range','',['+1']], 'ship-tech-terraform':['deepMine','',['2']],
 'ship-tech-resource':['','',['o','3k']],
 advtech1:['grayFed','|',['3vp']], advtech2:['research','>>',['2vp']],
 advtech3:['','=>',['q','5c']], advtech4:['mine','>',['2vp']],
 advtech5:['lab','|',['3vp']], advtech6:['sector','>',['o']],
 advtech7:['planetType','|',['vp']], advtech8:['g','>',['2vp']],
 advtech9:['station','>',['4vp']], advtech10:['sector','>',['2vp']],
 advtech11:['','=>',['3o']], advtech12:['grayFed','>',['5vp']],
 advtech13:['','=>',['3k']], advtech14:['mine','>>',['3vp']], advtech15:['station','>>',['3vp']],
 'advtech-asteroidpass':['asteroid','|',['2vp']], 'advtech-big':['big','>',['6vp']],
 'advtech-deep':['deepSector','>',['4vp']], 'advtech-deeppass':['deepSector','|',['2vp']],
 'advtech-qaction':['shipQ','>>',['4vp']], 'advtech-terra':['step','>>',['2vp']]
};
const federationSpecs={
 fed1:['12 VP (gray)',['12vp']], fed2:['8 VP + 1 QIC',['8vp','1q']],
 fed3:['8 VP + 2 power tokens',['8vp','2t']], fed4:['7 VP + 2 ore',['7vp','2o']],
 fed5:['7 VP + 6 credits',['7vp','6c']], fed6:['6 VP + 2 knowledge',['6vp','2k']],
 gleens:['Gleens · 1 ore + 1 knowledge + 2 credits',['o','k','2c']],
 'ship-fed-credit':['8 VP + 8 credits',['8vp','8c']],
 'ship-fed-knowledge':['4 VP + 4 knowledge',['4vp','4k']],
 'ship-fed-orequic':['4 VP + 2 ore + 1 QIC',['4vp','2o','1q']],
 'ship-fed-power':['7 VP + 2 power tokens in Area III',['7vp','2ta3']],
 'ship-fed-range':['Free mine · Unlimited range',['mine','range','∞']],
 'ship-fed-tech':['Tech tile of choice',['tech']],
 'ship-fed-terraform':['Free mine · 3 terraforming steps',['deepMine','3']],
 'ship-fed-vp':['12 VP (green)',['12vp']]
};
function techId(id){return has(techAliases,id)?techAliases[id]:id;}
function academyReward(faction){
 const key=factionKey(faction);
 return !key?'QIC or credits':key==='baltaks'?'Credits':'QIC';
}
function buildingName(i,faction){return buildingNames[i]+(i===5?' · '+academyReward(faction):'');}
function label(dimension,id){
 if(dimension==='ships')return has(shipNames,id)?shipNames[id]:'Unknown ship';
 if(dimension==='federations')return has(federationSpecs,id)?federationSpecs[id][0]:'Unknown federation token';
 return globalThis.GaiaTiles?.label(dimension,id)||'Unknown tech tile';
}
function describe(dimension,value,faction){
 if(!Array.isArray(value))return 'Not recorded';
 if(dimension==='tracks')return value.slice(0,research.length).map((n,i)=>research[i][0]+': '+n).join(', ')||none.tracks;
 if(dimension==='buildings')return value.slice(0,buildingKeys.length).flatMap((n,i)=>n>0?[n+' × '+buildingName(i,faction)]:[]).join(', ')||none.buildings;
 if(!value.length)return none[dimension]||'None';
 return [...frequencies(value)].map(([id,n])=>label(dimension,id)+(n>1?' × '+n:'')).join(', ');
}
// Size the nested SVG explicitly. Resource assets can be embedded in images
// without network, and all renderer values originate from static maps.
function vector(key,x,y,width,height=width,color){
 const base=vectors[key];
 const shaded=color?base.replace(/#(D1D1D6|E5E5EA|F2F2F7|B6B6B6)/gi,gray=>{
  const shade=parseInt(gray.slice(1,3),16)/242;
  return 'rgb('+[1,3,5].map(i=>Math.round(parseInt(color.slice(i,i+2),16)*shade)).join(',')+')';
 }):base;
 // Some upstream resources share gradient IDs. Namespace each instance so a
 // composite's definitions never replace another piece's shading.
 const prefix='v'+key+String(x).replaceAll('-','m').replaceAll('.','d')+String(y).replaceAll('-','m').replaceAll('.','d')+'_';
 return shaded.replaceAll(/(id="|url\(#)([a-zA-Z0-9_-]+)/g,(_,before,id)=>before+prefix+id)
  .replace('<svg',`<svg x="${x}" y="${y}" width="${width}" height="${height}"`);
}
function svg(content){return 'data:image/svg+xml,'+encodeURIComponent(`<svg xmlns="${ns}" width="64" height="64" viewBox="0 0 64 64">${content}</svg>`);}
function text(x,y,value,size,fill='#101318',outline='none'){
 return `<text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" font-family="system-ui,sans-serif" font-size="${size}" font-weight="750" fill="${fill}" stroke="${outline}" stroke-width="1.2" paint-order="stroke">${value}</text>`;
}
const circle=(x,y,r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="#15151b" stroke-width="1.25"/>`;
const rect=(x,y,w,h,fill,r=3)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="#15151b" stroke-width="1.25"/>`;
const octagon=(er=8,color='#2080f0')=>`<path d="M${-er/2} ${-er}h${er}l${er/2} ${er/2}v${er}l${-er/2} ${er/2}h${-er}l${-er/2} ${-er/2}v${-er}Z" fill="${color}" stroke="#15151b" stroke-width="1.25"/>`;
function resource(code,x,y,size){
 const [,n='',kind=code]=String(code).match(/^(\d+)?([a-z0-9]+)$/)||[];
 let body='';
 switch(kind){
  case 'vp': body=vector('vp',-12,-12,24);break;
  case 'q': body=vector('qic',-14,-14,28);break;
  case 'o': body=rect(-9,-9,18,18,'#ddd',0);break;
  case 'c': body=circle(0,0,10,'#f2ff00');break;
  case 'k': body=octagon(10);break;
  case 'pw': body=circle(0,0,9.5,'#984ff1')+vector('charge',-10,-15,20,8);break;
  case 't': case 'ta3': body=circle(0,0,9.5,'#984ff1');if(kind==='ta3')body+=circle(8,-8,5,'#fff')+text(8,-8,'III',5);break;
  default: return '';
 }
 return `<g transform="translate(${x},${y}) scale(${size/24})">${body}${n?text(0,1,n,12,['k','vp','q'].includes(kind)?'#fff':'#101318',['k','vp','q'].includes(kind)?'#181824':'none'):''}</g>`;
}
function motif(name,x,y,size){
 const d=size/2;
 const g=(content)=>`<g transform="translate(${x},${y}) scale(${size/30})">${content}</g>`;
 if(has(vectors,name))return vector(name,x-d,y-d,size);
 switch(name){
  case 'g':return circle(x,y,d*.7,'#0a0');
  case 'asteroid':return circle(x,y,d*.65,'#ff66b3');
  case 'gaiaMine':return motif('g',x,y,size)+vector('mine',x-d*.65,y-d*.6,size*.65);
  case 'big':return vector('institute',x-d,y-d*.65,size*.63)+vector('academy',x-d*.08,y-d*.59,size*.63);
  case 'powerBuildings':return g(motif('big',0,-4,30)+[-12,-4,4,12].map(s=>circle(s,8,2.4,'#984ff1')).join(''));
  case 'deepSector':return g([[-5,-5],[4,0],[-5,5]].map(([a,b])=>`<path transform="translate(${a},${b})" d="M-5.8 0l3-5h5.6l3 5-3 5h-5.6Z" fill="white" stroke="#111" stroke-width=".8"/>`).join(''));
  case 'research':return g(rect(-13,-13,26,26,'#e9ebec',2)+'<path d="M-13 -5h26m-26 10h26M0 8V-8l-4 4m4-4 4 4" stroke="#15151b" stroke-width="1.5" fill="none"/>');
  case 'range':return g(vector('flatHex',-16,1,15,9)+vector('flatHex',1,1,15,9)+`<g transform="rotate(70)">${vector('rangeArrow',-5,-8,10,16)}</g>`);
  case 'deepMine':return g(vector('mine',-16,-12,17,24)+vector('step',0,-11,13,16)+vector('step',5,-1,13,16));
  case 'shipQ':return g(octagon(13,'#f9f3db')+resource('q',0,0,21));
  default:return resource(name,x,y,size);
 }
}
function buildSprite(i,faction){
 const key=buildingKeys[i],color=colors.get(factionKey(faction))||neutral;
 if(i<4)return svg(vector(key,2,2,60,60,color));
 const body=vector('academy',2,2,60,60,color);
 if(i===4)return svg(body+resource('k',32,35,30));
 const f=factionKey(faction);
 return svg(body+(f?resource(f==='baltaks'?'c':'q',32,35,30):resource('q',24,35,24)+resource('c',41,35,21)));
}
function trackSprite(i,n){
 const [,color,key]=research[i];
 return svg(rect(4,5,56,54,color,6)+motif(key,24,32,31)
   +rect(39,20,17,24,'#fff',3)+text(47.5,32,n,17));
}
function shipSprite(id){
 const [background,body]=shipMotifs[id];
 return svg(`<g transform="translate(32,32) scale(2.85)"><circle r="10" fill="${background}" stroke="#eee7d3" stroke-width=".6"/>${body}</g>`);
}
function fedSprite(id){
 const [,rewards]=federationSpecs[id];
 let art=vector(id==='fed1'?'grayFed':'fed',5,1,54,62);
 if(id==='ship-fed-range')art+=motif('mine',21,42,18)+motif('range',40,43,22)+text(40,55,'∞',10);
 else if(id==='ship-fed-terraform')art+=motif('deepMine',28,42,32)+text(44,48,'3',14,'#fff','#111');
 else if(id==='ship-fed-tech')art+=motif('tech',32,42,31);
 else rewards.forEach((reward,i)=>{
  const count=rewards.length;
  art+=resource(reward,count===1||i===2?32:20+24*i,i===2?30:count===1?44:47,count===1?25:22);
 });
 return svg(art);
}
function techSprite(id,advanced){
 const [condition,operator,rewards]=techSpecs[id];
 let art=rect(4,4,56,56,advanced?'#6888fa':'#e5e5ea',4);
 if(operator==='|')art+=rect(4,6,11,52,'#F8031D',2)
   +`<g transform="rotate(-90 9.5 32)">${text(9.5,32,'PASS',9,'white')}</g>`;
 if(operator==='=>')art+=`<g transform="translate(32,32)">${octagon(23,'#ff9500')}</g>`;
 if(operator==='+')art+=text(16,32,'+',27,'#fff','#171722');
 if(id==='ship-tech-range')art+=motif('range',31,36,40)+text(45,19,'+1',16);
 else if(id==='ship-tech-terraform')art+=motif('deepMine',30,35,42)+text(46,49,'2',15);
 else if(id==='tech3')art+=motif(condition,32,32,43);
 else if(condition){
  art+=motif(condition,operator==='|'?29:24,37,32)+resource(rewards[0],47,18,25);
  if(operator==='>>')art+=text(44,45,'›',19,'#fff','#171722');
 }else{
  const start=operator==='+'?31:rewards.length===1?32:operator==='=>'?24:19;
  const spacing=operator==='+'?18:operator==='=>'?18:26;
  rewards.forEach((reward,i)=>art+=resource(reward,start+i*spacing,32,operator==='+'?20:25));
 }
 return svg(art);
}
const unknown=svg(rect(5,5,54,54,'#d1dae7',6)+text(32,32,'?',35));
const cache=new Map();
function cached(key,create){
 if(!cache.has(key))cache.set(key,create());
 return cache.get(key);
}
function frequencies(values){
 const counts=new Map();
 for(const value of values)counts.set(value,(counts.get(value)||0)+1);
 return counts;
}
function badges(dimension,value,faction){
 if(!Array.isArray(value))return [];
 if(dimension==='buildings'){
  const f=factionKey(faction),color=colors.get(f)||neutral;
  return value.slice(0,buildingKeys.length).flatMap((count,i)=>count>0?[{
   src:cached(`building/${i}/${color}/${i===5?academyReward(faction):''}`,()=>buildSprite(i,faction)),
   label:buildingName(i,faction),count
  }]:[]);
 }
 if(dimension==='tracks')return value.slice(0,research.length).flatMap((n,i)=>Number.isInteger(n)&&n>0&&n<=5?[{
  src:cached(`track/${i}/${n}`,()=>trackSprite(i,n)),label:research[i][0]+' level '+n
 }]:[]);
 const ids=frequencies(value);
 return [...ids].map(([id,count])=>{
  const canonical=techId(id);
  let src=unknown;
  if(dimension==='ships'&&has(shipMotifs,id))src=cached('ship/'+id,()=>shipSprite(id));
  if(dimension==='federations'&&has(federationSpecs,id))src=cached('fed/'+id,()=>fedSprite(id));
  if(['basic','advanced'].includes(dimension)&&has(techSpecs,canonical))
   src=cached(dimension+'/'+canonical,()=>techSprite(canonical,dimension==='advanced'));
  return {src,label:label(dimension,id),count};
 });
}
const number=new Intl.NumberFormat();
const countNames={basic:'basic tech tile',advanced:'advanced tech tile',tracks:'total research level',ships:'ship',federations:'federation'};
const familyNames=['Mines','Trading Stations','Research Labs','Planetary Institute','Academy 1','Academy 2'];
function groupLabel(cell,faction){
 if(cell.other)return '+'+number.format(cell.other)+' more groups';
 if(cell.end)return 'No more buildings';
 if(cell.family!==undefined)return familyNames[cell.family];
 if(cell.count!==undefined)return number.format(cell.count)+' '+countNames[cell.dimension]+(cell.count===1?'':'s');
 return cell.dimension?describe(cell.dimension,cell.value,faction):'Exact opening';
}
return {describe,badges,groupLabel};
})();

if(typeof module==='object'&&module.exports)module.exports=gaiaExplorerIcons;else globalThis.GaiaExplorerIcons=gaiaExplorerIcons;
