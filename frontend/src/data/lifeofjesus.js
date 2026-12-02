// The life of Christ, in order, from the Annunciation to the Ascension.
//
// The text is the Gospel narrative and the Creed, both free to use. The
// paintings are Gebhard Fugel (German, 1863-1939), public domain.
//
// `year` is a sort key only, never shown: what the rail prints is the
// label, which here is the Gospel reference rather than a date, because
// the Gospels do not date these events and inventing years would be
// dressing a guess up as a fact.
export const LIFE_TOPIC = {
  id: 'life-of-jesus',
  group: 'history',
  kind: 'timeline',
  title: { en: 'The life of Jesus', es: 'La vida de Jesús' },
  blurb: { en: 'Major events in the life of Christ', es: 'Acontecimientos principales de la vida de Cristo' },
  events: [
    {
      year: 1, label: { en: "Luke 1:26", es: "Lucas 1:26" },
      title: { en: "The Annunciation", es: "La Anunciación" },
      body: {
        en: "The angel Gabriel is sent to a virgin in Nazareth named Mary. She consents, and the Word is made flesh in her womb.",
        es: "El ángel Gabriel es enviado a una virgen de Nazaret llamada María. Ella consiente, y el Verbo se hace carne en su seno.",
      },
    },
    {
      year: 2, label: { en: "Luke 1:39", es: "Lucas 1:39" },
      title: { en: "The Visitation", es: "La Visitación" },
      body: {
        en: "Mary goes into the hill country to her cousin Elizabeth, who greets her as the mother of her Lord. Mary answers with the Magnificat.",
        es: "María va a la montaña a casa de su prima Isabel, que la saluda como la madre de su Señor. María responde con el Magníficat.",
      },
    },
    {
      year: 3, label: { en: "Luke 2:7", es: "Lucas 2:7" },
      img: "/life/02-nativity.jpg",
      caption: "Birth in Bethlehem — Gebhard Fugel, 1931",
      title: { en: "The birth in Bethlehem", es: "El nacimiento en Belén" },
      body: {
        en: "Mary and Joseph come to Bethlehem for the census and find no room at the inn. Christ is born and laid in a manger.",
        es: "María y José llegan a Belén para el censo y no encuentran lugar en la posada. Cristo nace y es puesto en un pesebre.",
      },
    },
    {
      year: 4, label: { en: "Luke 2:8", es: "Lucas 2:8" },
      img: "/life/03-shepherds.jpg",
      caption: "The Shepherds in the Field — Gebhard Fugel, 1939",
      title: { en: "The shepherds", es: "Los pastores" },
      body: {
        en: "The first to hear are shepherds keeping watch at night. The angel tells them a Saviour has been born, and they find the child exactly as they were told.",
        es: "Los primeros en saberlo son unos pastores que velaban de noche. El ángel les anuncia que ha nacido un Salvador, y encuentran al niño tal como se les dijo.",
      },
    },
    {
      year: 5, label: { en: "Luke 2:22", es: "Lucas 2:22" },
      img: "/life/05-presentation.jpg",
      caption: "Simeon and Anna — Gebhard Fugel, 1939",
      title: { en: "The Presentation in the Temple", es: "La Presentación en el Templo" },
      body: {
        en: "Forty days after the birth his parents bring him to the Temple. Simeon takes him in his arms and calls him a light of revelation to the Gentiles, and Anna speaks of him to all who await redemption.",
        es: "A los cuarenta días del nacimiento sus padres lo llevan al Templo. Simeón lo toma en brazos y lo llama luz para iluminar a las naciones, y Ana habla de él a cuantos esperaban la redención.",
      },
    },
    {
      year: 6, label: { en: "Matthew 2:1", es: "Mateo 2:1" },
      img: "/life/04-magi.jpg",
      caption: "The Holy Three Kings — Gebhard Fugel, 1931",
      title: { en: "The Magi", es: "Los Magos" },
      body: {
        en: "Wise men from the East follow a star to Bethlehem and offer gold, frankincense and myrrh. The first to adore him from outside Israel are Gentiles.",
        es: "Unos magos de Oriente siguen una estrella hasta Belén y ofrecen oro, incienso y mirra. Los primeros en adorarlo desde fuera de Israel son gentiles.",
      },
    },
    {
      year: 7, label: { en: "Matthew 2:13", es: "Mateo 2:13" },
      title: { en: "The flight into Egypt", es: "La huida a Egipto" },
      body: {
        en: "An angel warns Joseph in a dream and the family leaves for Egypt by night. Herod kills the children of Bethlehem behind them.",
        es: "Un ángel avisa a José en sueños y la familia parte a Egipto de noche. Herodes mata a los niños de Belén tras ellos.",
      },
    },
    {
      year: 8, label: { en: "Luke 2:46", es: "Lucas 2:46" },
      img: "/life/06-temple.jpg",
      caption: "Jesus at age 12 in the temple — Gebhard Fugel, 1935",
      title: { en: "Found in the Temple", es: "Hallado en el Templo" },
      body: {
        en: "At twelve he stays behind in Jerusalem, and after three days his parents find him among the teachers. He returns to Nazareth and is subject to them.",
        es: "A los doce años se queda en Jerusalén, y después de tres días sus padres lo encuentran entre los doctores. Vuelve a Nazaret y les está sujeto.",
      },
    },
    {
      year: 9, label: { en: "Matthew 3:13", es: "Mateo 3:13" },
      title: { en: "The baptism in the Jordan", es: "El bautismo en el Jordán" },
      body: {
        en: "John baptizes him in the Jordan, though he has no sin to wash away. The Spirit descends as a dove and the voice of the Father is heard: this is my beloved Son.",
        es: "Juan lo bautiza en el Jordán, aunque no tiene pecado que lavar. El Espíritu desciende como paloma y se oye la voz del Padre: este es mi Hijo amado.",
      },
    },
    {
      year: 10, label: { en: "Matthew 4:1", es: "Mateo 4:1" },
      title: { en: "The temptation in the desert", es: "Las tentaciones en el desierto" },
      body: {
        en: "The Spirit leads him into the desert, where he fasts forty days and is tempted three times. He answers every temptation out of scripture.",
        es: "El Espíritu lo lleva al desierto, donde ayuna cuarenta días y es tentado tres veces. Responde a cada tentación con la Escritura.",
      },
    },
    {
      year: 11, label: { en: "John 2:1", es: "Juan 2:1" },
      img: "/life/08-cana.jpg",
      caption: "The wedding in Kfar Khaura — Gebhard Fugel, 1931",
      title: { en: "The wedding at Cana", es: "Las bodas de Caná" },
      body: {
        en: "At his mother’s word he turns water into wine, the first of his signs. He shows his glory by it, and his disciples believe in him.",
        es: "A una palabra de su madre convierte el agua en vino, el primero de sus signos. Así manifiesta su gloria, y sus discípulos creen en él.",
      },
    },
    {
      year: 12, label: { en: "John 3:1", es: "Juan 3:1" },
      img: "/life/12-nicodemus.jpg",
      caption: "Jesus and Nicodemus — Gebhard Fugel, 1937",
      title: { en: "Nicodemus comes by night", es: "Nicodemo viene de noche" },
      body: {
        en: "A ruler of the Jews comes in the dark to question him. Unless a man be born again of water and the Spirit, he cannot enter the kingdom of God.",
        es: "Un jefe de los judíos viene de noche a preguntarle. Si uno no nace de nuevo, del agua y del Espíritu, no puede entrar en el reino de Dios.",
      },
    },
    {
      year: 13, label: { en: "Luke 4:16", es: "Lucas 4:16" },
      img: "/life/10-nazareth.jpg",
      caption: "Jesus preaches in the synagogue — Gebhard Fugel, 1931",
      title: { en: "Rejected at Nazareth", es: "Rechazado en Nazaret" },
      body: {
        en: "In his own synagogue he reads Isaiah and tells them the prophecy is fulfilled in their hearing. His neighbours drive him out of the town.",
        es: "En la sinagoga de su pueblo lee a Isaías y les dice que la profecía se cumple hoy. Sus vecinos lo echan fuera de la ciudad.",
      },
    },
    {
      year: 14, label: { en: "Luke 5:1", es: "Lucas 5:1" },
      img: "/life/09-call.jpg",
      caption: "Peter’s Fishing — Gebhard Fugel, 1931",
      title: { en: "The miraculous catch of fish", es: "La pesca milagrosa" },
      body: {
        en: "He teaches from Peter’s boat, then tells him to put out into the deep. After a catch that breaks the nets, Peter, James and John leave everything and follow him.",
        es: "Enseña desde la barca de Pedro y luego le manda remar mar adentro. Tras una pesca que rompe las redes, Pedro, Santiago y Juan lo dejan todo y lo siguen.",
      },
    },
    {
      year: 15, label: { en: "Matthew 5:1", es: "Mateo 5:1" },
      img: "/life/11-sermon.jpg",
      caption: "The Sermon on the Mount — Gebhard Fugel, 1932",
      title: { en: "The Sermon on the Mount", es: "El Sermón de la Montaña" },
      body: {
        en: "He goes up the mountain and gives the Beatitudes: blessed are the poor in spirit, the meek, the merciful, the clean of heart. The new law is given from a mountain, as the old one was.",
        es: "Sube al monte y da las bienaventuranzas: bienaventurados los pobres de espíritu, los mansos, los misericordiosos, los limpios de corazón. La nueva ley se da desde un monte, como la antigua.",
      },
    },
    {
      year: 16, label: { en: "Mark 4:35", es: "Marcos 4:35" },
      img: "/life/13-storm.jpg",
      caption: "The storm on the lake — Gebhard Fugel, 1932",
      title: { en: "The storm on the lake", es: "La tempestad en el lago" },
      body: {
        en: "He sleeps while the boat fills with water, then rises and commands the wind and the sea. The disciples ask who this is, that even the wind obeys him.",
        es: "Duerme mientras la barca se llena de agua; luego se levanta y manda al viento y al mar. Los discípulos se preguntan quién es este, que hasta el viento le obedece.",
      },
    },
    {
      year: 17, label: { en: "John 5:8", es: "Juan 5:8" },
      img: "/life/15-cripple.jpg",
      caption: "Jesus heals the crippled man — Gebhard Fugel, 1932",
      title: { en: "Rise, take up your bed", es: "Levántate, toma tu camilla" },
      body: {
        en: "A man has been sick for thirty-eight years with no one to carry him to the water. Jesus tells him to rise, take up his bed and walk, and he does.",
        es: "Un hombre lleva treinta y ocho años enfermo y no tiene quien lo lleve al agua. Jesús le dice que se levante, tome su camilla y ande, y lo hace.",
      },
    },
    {
      year: 18, label: { en: "Luke 7:11", es: "Lucas 7:11" },
      img: "/life/16-nain.jpg",
      caption: "The widow’s son in Nain — Gebhard Fugel, 1932",
      title: { en: "The widow’s son at Nain", es: "El hijo de la viuda de Naín" },
      body: {
        en: "He meets a funeral leaving the town and sees the mother, a widow with no other son. He touches the bier and gives him back to her alive.",
        es: "Se encuentra con un entierro que sale de la ciudad y ve a la madre, viuda y sin otro hijo. Toca el féretro y se lo devuelve vivo.",
      },
    },
    {
      year: 19, label: { en: "John 6:1", es: "Juan 6:1" },
      img: "/life/17-feeding.jpg",
      caption: "The feeding of the 5000 — Gebhard Fugel, 1911",
      title: { en: "The feeding of the five thousand", es: "La multiplicación de los panes" },
      body: {
        en: "Five loaves and two fish feed five thousand, with twelve baskets left over. The next day he tells them the bread he will give is his flesh.",
        es: "Cinco panes y dos peces alimentan a cinco mil, y sobran doce canastos. Al día siguiente les dice que el pan que él dará es su carne.",
      },
    },
    {
      year: 20, label: { en: "Matthew 14:22", es: "Mateo 14:22" },
      img: "/life/18-water.jpg",
      caption: "Jesus walks on the lake — Gebhard Fugel, 1931",
      title: { en: "Walking on the water", es: "Caminando sobre el agua" },
      body: {
        en: "He comes to them in the fourth watch of the night, walking on the sea. Peter walks out to him, doubts, begins to sink, and is caught by the hand.",
        es: "Viene hacia ellos de madrugada, caminando sobre el mar. Pedro sale a su encuentro, duda, comienza a hundirse y es tomado de la mano.",
      },
    },
    {
      year: 21, label: { en: "Mark 7:31", es: "Marcos 7:31" },
      img: "/life/14-ephphatha.jpg",
      caption: "Effata — Gebhard Fugel, 1932",
      title: { en: "Ephphatha", es: "Effetá" },
      body: {
        en: "He takes a deaf man aside, touches his ears and his tongue, and says Ephphatha, be opened. The Church keeps the gesture in the rite of baptism.",
        es: "Aparta a un sordo, le toca los oídos y la lengua y dice Effetá, ábrete. La Iglesia conserva ese gesto en el rito del bautismo.",
      },
    },
    {
      year: 22, label: { en: "Matthew 16:16", es: "Mateo 16:16" },
      title: { en: "Peter’s confession", es: "La confesión de Pedro" },
      body: {
        en: "At Caesarea Philippi he asks who they say he is. Peter answers that he is the Christ, the Son of the living God, and receives the keys.",
        es: "En Cesarea de Filipo pregunta quién dicen que es él. Pedro responde que es el Cristo, el Hijo de Dios vivo, y recibe las llaves.",
      },
    },
    {
      year: 23, label: { en: "Matthew 17:1", es: "Mateo 17:1" },
      title: { en: "The Transfiguration", es: "La Transfiguración" },
      body: {
        en: "On a high mountain his face shines like the sun before Peter, James and John. Moses and Elijah stand with him, and the voice from the cloud says: hear him.",
        es: "En un monte alto su rostro brilla como el sol ante Pedro, Santiago y Juan. Moisés y Elías están con él, y la voz desde la nube dice: escuchadlo.",
      },
    },
    {
      year: 24, label: { en: "Mark 10:14", es: "Marcos 10:14" },
      img: "/life/21-children.jpg",
      caption: "Unless you become like children. — Gebhard Fugel, 1932",
      title: { en: "Let the children come to me", es: "Dejad que los niños vengan a mí" },
      body: {
        en: "They try to keep the children away from him and he stops them: let the little children come to me, for of such is the kingdom of God. Unless you receive it as they do, you will not enter it.",
        es: "Quieren apartar de él a los niños y él lo impide: dejad que los niños vengan a mí, porque de los tales es el reino de Dios. Si no lo recibís como ellos, no entraréis en él.",
      },
    },
    {
      year: 25, label: { en: "John 11:1", es: "Juan 11:1" },
      img: "/life/20-lazarus.jpg",
      caption: "The resurrection of Lazarus — Gebhard Fugel, 1911",
      title: { en: "The raising of Lazarus", es: "La resurrección de Lázaro" },
      body: {
        en: "He weeps at the tomb of his friend, dead four days, and calls him out by name. It is the sign that decides his enemies on his death.",
        es: "Llora ante el sepulcro de su amigo, muerto hacía cuatro días, y lo llama por su nombre. Es el signo que decide a sus enemigos a darle muerte.",
      },
    },
    {
      year: 26, label: { en: "Matthew 21:1", es: "Mateo 21:1" },
      img: "/life/22-entry-palms.jpg",
      caption: "The Entry into Jerusalem — Gebhard Fugel, 1933",
      title: { en: "The entry into Jerusalem", es: "La entrada en Jerusalén" },
      body: {
        en: "He comes into the city on a donkey while the crowd spreads cloaks and branches and cries Hosanna. Within days he is arrested, condemned and crucified.",
        es: "Entra en la ciudad sobre un asno mientras la multitud extiende mantos y ramos y grita Hosanna. A los pocos días es arrestado, condenado y crucificado.",
      },
    },
    {
      year: 27, label: { en: "Luke 22:19", es: "Lucas 22:19" },
      img: "/life/23-supper-lords.jpg",
      caption: "The Lord’s Supper — Gebhard Fugel, 1937",
      title: { en: "The Last Supper", es: "La Última Cena" },
      body: {
        en: "On the night before he suffers he takes bread, blesses it and says: this is my body. He gives the chalice as his blood of the new covenant and tells them to do this in memory of him.",
        es: "La noche antes de padecer toma el pan, lo bendice y dice: esto es mi cuerpo. Da el cáliz como su sangre de la nueva alianza y les manda hacerlo en memoria suya.",
      },
    },
    {
      year: 28, label: { en: "Matthew 26:36", es: "Mateo 26:36" },
      img: "/life/24-gethsemane-prayer.jpg",
      caption: "Not my will, but yours be done. — Gebhard Fugel, 1938",
      title: { en: "The agony in the garden", es: "La agonía en el huerto" },
      body: {
        en: "In Gethsemane he asks that the chalice pass from him, and then: not my will but thine be done. His disciples sleep while his sweat becomes like drops of blood falling to the ground.",
        es: "En Getsemaní pide que pase de él el cáliz, y luego: no se haga mi voluntad, sino la tuya. Sus discípulos duermen mientras su sudor se vuelve como gotas de sangre que caen a tierra.",
      },
    },
    {
      year: 29, label: { en: "Matthew 26:47", es: "Mateo 26:47" },
      title: { en: "The arrest", es: "El prendimiento" },
      body: {
        en: "Judas comes with an armed crowd and betrays him with a kiss. He heals the ear Peter cut off, and the disciples leave him and flee.",
        es: "Judas llega con gente armada y lo entrega con un beso. Él cura la oreja que Pedro cortó, y los discípulos lo abandonan y huyen.",
      },
    },
    {
      year: 30, label: { en: "Matthew 26:57", es: "Mateo 26:57" },
      img: "/life/25-trial.jpg",
      caption: "Jesus is questioned by the high priest — Gebhard Fugel, 1933",
      title: { en: "Before the high priest", es: "Ante el sumo sacerdote" },
      body: {
        en: "Taken by night to Caiaphas, he is silent under false witness. Put on oath whether he is the Christ, he answers that he is, and is condemned for blasphemy.",
        es: "Llevado de noche ante Caifás, calla ante los falsos testigos. Puesto bajo juramento sobre si es el Cristo, responde que lo es, y lo condenan por blasfemia.",
      },
    },
    {
      year: 31, label: { en: "Matthew 27:24", es: "Mateo 27:24" },
      img: "/life/26-pilate.jpg",
      caption: "The Way of the Cross, first station — Gebhard Fugel",
      title: { en: "Condemned by Pilate", es: "Condenado por Pilato" },
      body: {
        en: "Pilate finds no cause in him, washes his hands in front of the crowd, and hands him over to be crucified. The first station of the cross.",
        es: "Pilato no halla culpa en él, se lava las manos ante la multitud y lo entrega para ser crucificado. La primera estación del via crucis.",
      },
    },
    {
      year: 32, label: { en: "Matthew 27:28", es: "Mateo 27:28" },
      img: "/life/27-scourged.jpg",
      caption: "Jesus mocked — Gebhard Fugel, 1911",
      title: { en: "Scourged and crowned with thorns", es: "Azotado y coronado de espinas" },
      body: {
        en: "The soldiers scourge him, put a crown of thorns on his head and a reed in his hand, and kneel to mock him as king of the Jews.",
        es: "Los soldados lo azotan, le ponen una corona de espinas y una caña en la mano, y se arrodillan para burlarse de él como rey de los judíos.",
      },
    },
    {
      year: 33, label: { en: "Luke 23:26", es: "Lucas 23:26" },
      img: "/life/28-cross.jpg",
      caption: "The Way of the Cross — Gebhard Fugel",
      title: { en: "He carries his cross", es: "Carga con su cruz" },
      body: {
        en: "He goes out carrying his own cross, and Simon of Cyrene is pressed into carrying it behind him. The women of Jerusalem weep as he passes.",
        es: "Sale cargando su propia cruz, y obligan a Simón de Cirene a llevarla tras él. Las mujeres de Jerusalén lloran a su paso.",
      },
    },
    {
      year: 34, label: { en: "John 19:17", es: "Juan 19:17" },
      img: "/life/29-crucifixion-station12.jpg",
      caption: "The Way of the Cross, twelfth station \u2014 Gebhard Fugel",
      title: { en: "The Crucifixion", es: "La Crucifixión" },
      body: {
        en: "He is crucified at Golgotha between two thieves, gives his mother to the disciple, and dies about the ninth hour. It is finished.",
        es: "Es crucificado en el Gólgota entre dos ladrones, entrega su madre al discípulo y muere hacia la hora nona. Todo está cumplido.",
      },
    },
    {
      year: 35, label: { en: "Matthew 27:59", es: "Mateo 27:59" },
      title: { en: "The burial", es: "La sepultura" },
      body: {
        en: "Joseph of Arimathea takes the body down, wraps it in clean linen and lays it in a new tomb. A stone is rolled across the entrance and sealed.",
        es: "José de Arimatea baja el cuerpo, lo envuelve en una sábana limpia y lo pone en un sepulcro nuevo. Se cierra la entrada con una piedra y se sella.",
      },
    },
    {
      year: 36, label: { en: "Matthew 28:1", es: "Mateo 28:1" },
      img: "/life/30-resurrection.jpg",
      caption: "The Resurrection — Gebhard Fugel, 1911",
      title: { en: "The Resurrection", es: "La Resurrección" },
      body: {
        en: "On the third day the stone is rolled back and the tomb is empty. He is risen, as he said.",
        es: "Al tercer día la piedra está removida y el sepulcro vacío. Ha resucitado, como lo había dicho.",
      },
    },
    {
      year: 37, label: { en: "John 20:11", es: "Juan 20:11" },
      img: "/life/31-magdalene.jpg",
      caption: "The Risen Jesus and Mary — Gebhard Fugel, 1931",
      title: { en: "Mary Magdalene at the tomb", es: "María Magdalena en el sepulcro" },
      body: {
        en: "She takes him for the gardener until he says her name. She is the first sent to tell the apostles that he lives.",
        es: "Lo confunde con el hortelano hasta que él la llama por su nombre. Ella es la primera enviada a decir a los apóstoles que vive.",
      },
    },
    {
      year: 38, label: { en: "Luke 24:13", es: "Lucas 24:13" },
      img: "/life/32-emmaus.jpg",
      caption: "The journey to Emmaus — Gebhard Fugel, 1911",
      title: { en: "The road to Emmaus", es: "El camino de Emaús" },
      body: {
        en: "He walks with two disciples who do not know him and opens the scriptures to them. They recognise him in the breaking of the bread.",
        es: "Camina con dos discípulos que no lo reconocen y les explica las Escrituras. Lo reconocen al partir el pan.",
      },
    },
    {
      year: 39, label: { en: "John 20:24", es: "Juan 20:24" },
      img: "/life/33-thomas.jpg",
      caption: "Doubting Thomas — Gebhard Fugel, 1932",
      title: { en: "My Lord and my God", es: "Señor mío y Dios mío" },
      body: {
        en: "Thomas will not believe without putting his hand into the side. Eight days later Christ stands among them and offers him the wounds, and Thomas answers: my Lord and my God.",
        es: "Tomás no quiere creer sin meter la mano en el costado. Ocho días después Cristo se presenta entre ellos y le ofrece las llagas, y Tomás responde: Señor mío y Dios mío.",
      },
    },
    {
      year: 40, label: { en: "Matthew 28:19", es: "Mateo 28:19" },
      title: { en: "The Great Commission", es: "El envío a las naciones" },
      body: {
        en: "On a mountain in Galilee he sends them to all nations, to baptize in the name of the Father and of the Son and of the Holy Spirit. He promises to be with them to the end of the world.",
        es: "En un monte de Galilea los envía a todas las naciones, a bautizar en el nombre del Padre y del Hijo y del Espíritu Santo. Les promete estar con ellos hasta el fin del mundo.",
      },
    },
    {
      year: 41, label: { en: "Acts 1:9", es: "Hechos 1:9" },
      img: "/life/34-ascension.jpg",
      caption: "Ascension — Gebhard Fugel, 1911",
      title: { en: "The Ascension", es: "La Ascensión" },
      body: {
        en: "Forty days after rising he leads them out and is taken up, and a cloud receives him out of their sight. Two angels tell them he will come back the same way.",
        es: "Cuarenta días después de resucitar los lleva fuera y es elevado, y una nube lo oculta a sus ojos. Dos ángeles les dicen que volverá del mismo modo.",
      },
    },
  ],
}

export default LIFE_TOPIC
