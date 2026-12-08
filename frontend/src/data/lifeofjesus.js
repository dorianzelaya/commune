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
  group: 'topics',
  kind: 'timeline',
  title: { en: 'The life of Jesus', es: 'La vida de Jesús' },
  blurb: { en: 'Major events in the life of Christ', es: 'Acontecimientos principales de la vida de Cristo' },
  // Where the five chapters begin, by index into `events`. Chapters are
  // headings laid over the order below, not a reordering of it: `at` is
  // the first event of each, the events themselves are untouched, and
  // the rail runs through unbroken.
  chapters: [
    { at: 0, numeral: 'I',
      title: { en: 'The Incarnation and Childhood',
               es: 'La Encarnación y la infancia' } },
    { at: 7, numeral: 'II',
      title: { en: 'The Beginning of His Ministry',
               es: 'El comienzo de su ministerio' } },
    { at: 13, numeral: 'III',
      title: { en: 'The Public Ministry',
               es: 'El ministerio público' } },
    { at: 24, numeral: 'IV',
      title: { en: 'Holy Week and the Passion',
               es: 'La Semana Santa y la Pasión' } },
    { at: 34, numeral: 'V',
      title: { en: 'The Resurrection and Ascension',
               es: 'La Resurrección y la Ascensión' } },
  ],
  events: [
    {
      year: 1, label: { en: "Luke 1:26-38", es: "Lucas 1:26-38" },
      title: { en: "The Annunciation", es: "La Anunciación" },
      body: {
        en: "The angel Gabriel appears to Mary in Nazareth and announces that she will give birth to Jesus, the Son of God. Mary willingly accepts God's plan, and Jesus is conceived in her womb through the power of the Holy Spirit.",
        es: "El ángel Gabriel se aparece a María en Nazaret y le anuncia que dará a luz a Jesús, el Hijo de Dios. María acepta libremente el plan de Dios, y Jesús es concebido en su seno por obra del Espíritu Santo.",
      },
      scripture: { slug: "luke", chapter: 1, verse: 26, verseEnd: 38 },
    },
    {
      year: 2, label: { en: "Luke 2:1-7", es: "Lucas 2:1-7" },
      img: "/life/02-nativity.jpg",
      imgW: 640, imgH: 488,
      caption: "Birth in Bethlehem — Gebhard Fugel, 1931",
      title: { en: "Jesus Is Born in Bethlehem", es: "Jesús nace en Belén" },
      body: {
        en: "The Roman emperor Augustus orders a census, requiring Joseph to travel with Mary to Bethlehem, the town of his ancestors. While they are there, Mary gives birth to Jesus and lays him in a manger because there is no room for them in the place where they are staying.",
        es: "El emperador romano Augusto ordena un censo, y José tiene que viajar con María a Belén, la ciudad de sus antepasados. Allí María da a luz a Jesús y lo acuesta en un pesebre, porque no hay sitio para ellos donde se alojaban.",
      },
      scripture: { slug: "luke", chapter: 2, verse: 1, verseEnd: 7 },
    },
    {
      year: 3, label: { en: "Luke 2:8-20", es: "Lucas 2:8-20" },
      img: "/life/03-shepherds.jpg",
      imgW: 640, imgH: 494,
      caption: "The Shepherds in the Field — Gebhard Fugel, 1939",
      title: { en: "The Shepherds Visit Jesus", es: "Los pastores visitan a Jesús" },
      body: {
        en: "An angel appears to shepherds watching their flocks at night and announces that the Savior has been born in Bethlehem. The shepherds hurry to find Jesus and discover him lying in a manger, just as the angel had told them.",
        es: "Un ángel se aparece de noche a unos pastores que cuidaban sus rebaños y les anuncia que ha nacido el Salvador en Belén. Los pastores van deprisa, encuentran a Jesús acostado en un pesebre, tal como el ángel les había dicho.",
      },
      scripture: { slug: "luke", chapter: 2, verse: 8, verseEnd: 20 },
    },
    {
      year: 4, label: { en: "Luke 2:22-38", es: "Lucas 2:22-38" },
      img: "/life/05-presentation.jpg",
      imgW: 640, imgH: 851,
      caption: "Simeon and Anna — Gebhard Fugel, 1939",
      title: { en: "The Presentation in the Temple", es: "La Presentación en el Templo" },
      body: {
        en: "Forty days after the birth his parents bring him to the Temple. Simeon takes him in his arms and calls him a light of revelation to the Gentiles, and Anna speaks of him to all who await redemption.",
        es: "A los cuarenta días del nacimiento sus padres lo llevan al Templo. Simeón lo toma en brazos y lo llama luz para iluminar a las naciones, y Ana habla de él a cuantos esperaban la redención.",
      },
      scripture: { slug: "luke", chapter: 2, verse: 22, verseEnd: 38 },
    },
    {
      year: 5, label: { en: "Matthew 2:1-12", es: "Mateo 2:1-12" },
      img: "/life/04-magi.jpg",
      imgW: 640, imgH: 886,
      caption: "The Holy Three Kings — Gebhard Fugel, 1931",
      title: { en: "The Magi Visit Jesus", es: "Los Magos visitan a Jesús" },
      body: {
        en: "Wise men from the East follow a star in search of the newborn King of the Jews. They find Jesus in Bethlehem, worship him, and present gifts of gold, frankincense, and myrrh.",
        es: "Unos sabios de Oriente siguen una estrella en busca del rey de los judíos recién nacido. Lo encuentran en Belén, lo adoran y le presentan oro, incienso y mirra.",
      },
      scripture: { slug: "matthew", chapter: 2, verse: 1, verseEnd: 12 },
    },
    {
      year: 6, label: { en: "Matthew 2:13-15", es: "Mateo 2:13-15" },
      title: { en: "Joseph Flees to Egypt with Mary and Jesus", es: "José huye a Egipto con María y Jesús" },
      body: {
        en: "An angel warns Joseph in a dream that King Herod intends to kill Jesus. Joseph immediately takes Mary and Jesus to Egypt, where they remain until Herod’s death.",
        es: "Un ángel avisa a José en sueños de que el rey Herodes quiere matar a Jesús. José lleva enseguida a María y a Jesús a Egipto, donde permanecen hasta la muerte de Herodes.",
      },
      scripture: { slug: "matthew", chapter: 2, verse: 13, verseEnd: 15 },
    },
    {
      year: 7, label: { en: "Luke 2:41-52", es: "Lucas 2:41-52" },
      img: "/life/06-temple.jpg",
      imgW: 640, imgH: 855,
      caption: "Jesus at age 12 in the temple — Gebhard Fugel, 1935",
      title: { en: "Jesus Is Found in the Temple", es: "Jesús es hallado en el Templo" },
      body: {
        en: "At twelve years old, Jesus travels with Mary and Joseph to Jerusalem for Passover. On their journey home, they discover he is missing and spend three days searching for him. They find him in the Temple, listening to the teachers and asking them questions. Jesus then returns to Nazareth with his parents and obeys them.",
        es: "A los doce años Jesús va con María y José a Jerusalén para la Pascua. De vuelta a casa advierten que falta y lo buscan durante tres días. Lo encuentran en el Templo, escuchando a los maestros y haciéndoles preguntas. Después regresa a Nazaret con sus padres y les obedece.",
      },
      scripture: { slug: "luke", chapter: 2, verse: 41, verseEnd: 52 },
    },
    {
      year: 8, label: { en: "Matthew 3:13-17", es: "Mateo 3:13-17" },
      title: { en: "Jesus Is Baptized in the Jordan River", es: "Jesús es bautizado en el Jordán" },
      body: {
        en: "Jesus comes to John the Baptist to be baptized in the Jordan River, although he is without sin. As Jesus emerges from the water, the Holy Spirit descends upon him like a dove, and God the Father declares from heaven that Jesus is his beloved Son.",
        es: "Jesús se acerca a Juan el Bautista para ser bautizado en el Jordán, aunque está sin pecado. Al salir del agua, el Espíritu Santo desciende sobre él como una paloma, y Dios Padre declara desde el cielo que Jesús es su Hijo amado.",
      },
      scripture: { slug: "matthew", chapter: 3, verse: 13, verseEnd: 17 },
    },
    {
      year: 9, label: { en: "Matthew 4:1-11", es: "Mateo 4:1-11" },
      title: { en: "Jesus Is Tempted in the Desert", es: "Jesús es tentado en el desierto" },
      body: {
        en: "The Holy Spirit leads Jesus into the desert, where he fasts for forty days and nights. The devil tempts him three times, trying to persuade him to disobey God. Jesus rejects every temptation by quoting Scripture and remains faithful to his Father.",
        es: "El Espíritu Santo lleva a Jesús al desierto, donde ayuna cuarenta días con sus noches. El demonio lo tienta tres veces, intentando que desobedezca a Dios. Jesús rechaza cada tentación citando la Escritura y permanece fiel a su Padre.",
      },
      scripture: { slug: "matthew", chapter: 4, verse: 1, verseEnd: 11 },
    },
    {
      year: 10, label: { en: "John 2:1-11", es: "Juan 2:1-11" },
      img: "/life/08-cana.jpg",
      imgW: 640, imgH: 492,
      caption: "The wedding in Kfar Khaura — Gebhard Fugel, 1931",
      title: { en: "Jesus Turns Water into Wine", es: "Jesús convierte el agua en vino" },
      body: {
        en: "During a wedding celebration in Cana, the hosts run out of wine. Mary brings the problem to Jesus, who performs his first miracle recorded in John’s Gospel by turning water into wine. Through this miracle, Jesus reveals his divine power, and his disciples grow in faith.",
        es: "Durante una boda en Caná se acaba el vino. María se lo dice a Jesús, que hace así el primer milagro que recoge el Evangelio de Juan al convertir el agua en vino. Con este signo manifiesta su poder divino, y sus discípulos crecen en la fe.",
      },
      scripture: { slug: "john", chapter: 2, verse: 1, verseEnd: 11 },
    },
    {
      year: 11, label: { en: "John 3:1-21", es: "Juan 3:1-21" },
      img: "/life/12-nicodemus.jpg",
      imgW: 640, imgH: 489,
      caption: "Jesus and Nicodemus — Gebhard Fugel, 1937",
      title: { en: "Jesus Teaches Nicodemus About Being Born Again", es: "Jesús enseña a Nicodemo sobre nacer de nuevo" },
      body: {
        en: "Nicodemus, a Pharisee and Jewish religious leader, visits Jesus at night to speak with him about his teachings. Jesus explains that entering the Kingdom of God requires a spiritual rebirth through water and the Holy Spirit.",
        es: "Nicodemo, fariseo y jefe de los judíos, visita a Jesús de noche para hablar con él de su enseñanza. Jesús le explica que entrar en el reino de Dios exige un nuevo nacimiento del agua y del Espíritu Santo.",
      },
      scripture: { slug: "john", chapter: 3, verse: 1, verseEnd: 21 },
    },
    {
      year: 12, label: { en: "Luke 4:16-30", es: "Lucas 4:16-30" },
      img: "/life/10-nazareth.jpg",
      imgW: 640, imgH: 890,
      caption: "Jesus preaches in the synagogue — Gebhard Fugel, 1931",
      title: { en: "Jesus Is Rejected in Nazareth", es: "Jesús es rechazado en Nazaret" },
      body: {
        en: "Jesus returns to Nazareth, where he grew up, and reads a prophecy from Isaiah in the synagogue. He announces that the prophecy is being fulfilled through him. The people become angry at his words and attempt to throw him from a cliff, but Jesus passes through the crowd and leaves.",
        es: "Jesús vuelve a Nazaret, donde se crió, y lee en la sinagoga una profecía de Isaías. Anuncia que esa profecía se cumple en él. La gente se enfurece con sus palabras e intenta despeñarlo, pero Jesús pasa por medio de ellos y se va.",
      },
      scripture: { slug: "luke", chapter: 4, verse: 16, verseEnd: 30 },
    },
    {
      year: 13, label: { en: "Luke 5:1-11", es: "Lucas 5:1-11" },
      img: "/life/09-call.jpg",
      imgW: 640, imgH: 488,
      caption: "Peter’s Fishing — Gebhard Fugel, 1931",
      title: { en: "The Miraculous Catch of Fish", es: "La pesca milagrosa" },
      body: {
        en: "Jesus teaches a crowd from Simon Peter's fishing boat on the Sea of Galilee. Afterward, he tells Peter to lower his nets, even though the fishermen have caught nothing all night. They catch so many fish that their nets begin to tear and their boats nearly sink. Witnessing this miracle, Peter, James, and John leave everything behind to follow Jesus.",
        es: "Jesús enseña a la multitud desde la barca de Simón Pedro, en el mar de Galilea. Después le dice a Pedro que eche las redes, aunque los pescadores no han cogido nada en toda la noche. Recogen tantos peces que las redes empiezan a romperse y las barcas casi se hunden. Al ver el milagro, Pedro, Santiago y Juan lo dejan todo y siguen a Jesús.",
      },
      scripture: { slug: "luke", chapter: 5, verse: 1, verseEnd: 11 },
    },
    {
      year: 14, label: { en: "Matthew 5:1-12", es: "Mateo 5:1-12" },
      img: "/life/11-sermon.jpg",
      imgW: 640, imgH: 848,
      caption: "The Sermon on the Mount — Gebhard Fugel, 1932",
      title: { en: "The Sermon on the Mount", es: "El Sermón de la Montaña" },
      body: {
        en: "Jesus goes up a mountain and begins teaching his disciples and the gathered crowds about how to live according to God's will. He introduces the Beatitudes, declaring that the poor in spirit, the meek, the merciful, and those who seek righteousness are blessed. Through his teachings, Jesus reveals the values of the Kingdom of Heaven.",
        es: "Jesús sube a un monte y empieza a enseñar a sus discípulos y a la multitud cómo vivir según la voluntad de Dios. Proclama las bienaventuranzas y declara dichosos a los pobres de espíritu, a los mansos, a los misericordiosos y a los que buscan la justicia. Con su enseñanza, Jesús da a conocer los valores del reino de los cielos.",
      },
      scripture: { slug: "matthew", chapter: 5, verse: 1, verseEnd: 12 },
    },
    {
      year: 15, label: { en: "Mark 4:35-41", es: "Marcos 4:35-41" },
      img: "/life/13-storm.jpg",
      imgW: 640, imgH: 485,
      caption: "The storm on the lake — Gebhard Fugel, 1932",
      title: { en: "Jesus Calms the Storm", es: "Jesús calma la tempestad" },
      body: {
        en: "Jesus and his disciples are crossing the Sea of Galilee by boat when a violent storm threatens to sink them. While Jesus sleeps, the frightened disciples wake him and beg for help. Jesus commands the wind and waves to be still, and the storm immediately stops.",
        es: "Jesús y sus discípulos cruzan en barca el mar de Galilea cuando una tormenta violenta amenaza con hundirlos. Mientras Jesús duerme, los discípulos aterrados lo despiertan y le piden ayuda. Jesús manda callar al viento y a las olas, y la tormenta cesa al instante.",
      },
      scripture: { slug: "mark", chapter: 4, verse: 35, verseEnd: 41 },
    },
    {
      year: 16, label: { en: "John 5:1-9", es: "Juan 5:1-9" },
      img: "/life/15-cripple.jpg",
      imgW: 640, imgH: 489,
      caption: "Jesus heals the crippled man — Gebhard Fugel, 1932",
      title: { en: "Jesus Heals a Man at the Pool of Bethesda", es: "Jesús cura a un hombre en la piscina de Betesda" },
      body: {
        en: "Near a pool in Jerusalem, Jesus encounters a man who has been ill for thirty-eight years. Jesus asks if he wants to be healed and tells him to get up, pick up his mat, and walk. The man is immediately healed and begins walking.",
        es: "Junto a una piscina de Jerusalén, Jesús encuentra a un hombre enfermo desde hacía treinta y ocho años. Le pregunta si quiere quedar sano y le manda levantarse, tomar su camilla y andar. El hombre queda curado al instante y echa a andar.",
      },
      scripture: { slug: "john", chapter: 5, verse: 1, verseEnd: 9 },
    },
    {
      year: 17, label: { en: "Luke 7:11-17", es: "Lucas 7:11-17" },
      img: "/life/16-nain.jpg",
      imgW: 640, imgH: 492,
      caption: "The widow’s son in Nain — Gebhard Fugel, 1932",
      title: { en: "Jesus Raises a Widow’s Son from the Dead", es: "Jesús resucita al hijo de una viuda" },
      body: {
        en: "As Jesus approaches the town of Nain, he encounters a funeral procession for the only son of a widowed mother. Moved with compassion, Jesus approaches the coffin and commands the young man to rise. The man comes back to life, and Jesus reunites him with his mother.",
        es: "Al acercarse a la ciudad de Naín, Jesús se encuentra con el entierro del hijo único de una viuda. Conmovido de compasión, se acerca al féretro y manda al joven levantarse. El muchacho vuelve a la vida, y Jesús lo devuelve a su madre.",
      },
      scripture: { slug: "luke", chapter: 7, verse: 11, verseEnd: 17 },
    },
    {
      year: 18, label: { en: "John 6:1-15", es: "Juan 6:1-15" },
      img: "/life/17-feeding.jpg",
      imgW: 640, imgH: 637,
      caption: "The feeding of the 5000 — Gebhard Fugel, 1911",
      title: { en: "Jesus Feeds the Five Thousand", es: "Jesús da de comer a cinco mil" },
      body: {
        en: "A large crowd follows Jesus to the Sea of Galilee, where he sees that the people need food. With only five loaves of bread and two fish provided by a boy, Jesus gives thanks and distributes the food among the crowd. Everyone eats until they are satisfied, and the disciples collect twelve baskets of leftovers. Through this miracle, Jesus demonstrates his divine power and compassion.",
        es: "Una gran multitud sigue a Jesús hasta el mar de Galilea, donde ve que la gente necesita comer. Con solo cinco panes y dos peces que le da un muchacho, Jesús da gracias y reparte la comida entre la multitud. Todos comen hasta quedar saciados, y los discípulos recogen doce canastos de sobras. Con este milagro, Jesús muestra su poder divino y su compasión.",
      },
      scripture: { slug: "john", chapter: 6, verse: 1, verseEnd: 15 },
    },
    {
      year: 19, label: { en: "Matthew 14:22-33", es: "Mateo 14:22-33" },
      img: "/life/18-water.jpg",
      imgW: 640, imgH: 491,
      caption: "Jesus walks on the lake — Gebhard Fugel, 1931",
      title: { en: "Jesus Walks on Water", es: "Jesús camina sobre el agua" },
      body: {
        en: "After feeding a large crowd, Jesus sends his disciples across the Sea of Galilee in a boat while he remains behind to pray. During the night, he approaches them by walking on the water. Peter attempts to walk toward Jesus but begins to sink when he becomes afraid. Jesus reaches out and saves him.",
        es: "Después de dar de comer a una multitud, Jesús envía a sus discípulos a cruzar el mar de Galilea en barca mientras él se queda a orar. De madrugada se acerca a ellos caminando sobre el agua. Pedro intenta ir hacia él, pero empieza a hundirse cuando le entra miedo. Jesús extiende la mano y lo salva.",
      },
      scripture: { slug: "matthew", chapter: 14, verse: 22, verseEnd: 33 },
    },
    {
      year: 20, label: { en: "Mark 7:31-37", es: "Marcos 7:31-37" },
      img: "/life/14-ephphatha.jpg",
      imgW: 640, imgH: 846,
      caption: "Effata — Gebhard Fugel, 1932",
      title: { en: "Jesus Heals a Deaf Man", es: "Jesús cura a un sordo" },
      body: {
        en: "A man who cannot hear and has difficulty speaking is brought to Jesus for healing. Jesus takes him aside, touches his ears and tongue, and says “Ephphatha,” meaning “Be opened.” The man’s hearing is restored, and he is able to speak clearly.",
        es: "Le llevan a un hombre que no oye y habla con dificultad para que lo cure. Jesús lo aparta, le toca los oídos y la lengua y dice «Effetá», que significa «ábrete». El hombre recupera el oído y habla con claridad.",
      },
      scripture: { slug: "mark", chapter: 7, verse: 31, verseEnd: 37 },
    },
    {
      year: 21, label: { en: "Matthew 16:13-20", es: "Mateo 16:13-20" },
      title: { en: "Peter Declares Jesus the Son of God", es: "Pedro confiesa que Jesús es el Hijo de Dios" },
      body: {
        en: "Near Caesarea Philippi, Jesus asks his disciples who they believe him to be. Peter declares that Jesus is the Messiah, the Son of the living God. Jesus tells Peter that he will build his Church upon him and promises him authority within the Church, symbolized by the keys to the Kingdom of Heaven.",
        es: "Cerca de Cesarea de Filipo, Jesús pregunta a sus discípulos quién creen que es él. Pedro declara que Jesús es el Mesías, el Hijo de Dios vivo. Jesús le dice que sobre él edificará su Iglesia y le promete autoridad en ella, simbolizada en las llaves del reino de los cielos.",
      },
      scripture: { slug: "matthew", chapter: 16, verse: 13, verseEnd: 20 },
    },
    {
      year: 22, label: { en: "Matthew 17:1-8", es: "Mateo 17:1-8" },
      title: { en: "The Transfiguration of Jesus", es: "La Transfiguración de Jesús" },
      body: {
        en: "Jesus takes Peter, James, and John up a mountain, where his appearance is transformed before them. His face shines like the sun, his clothes become dazzling white, and Moses and Elijah appear beside him. God the Father speaks from a cloud, declaring Jesus his beloved Son and commanding the disciples to listen to him.",
        es: "Jesús sube a un monte con Pedro, Santiago y Juan, y allí su aspecto se transforma ante ellos. Su rostro brilla como el sol, sus vestidos se vuelven de un blanco deslumbrante y aparecen junto a él Moisés y Elías. Dios Padre habla desde una nube, declara que Jesús es su Hijo amado y manda a los discípulos escucharlo.",
      },
      scripture: { slug: "matthew", chapter: 17, verse: 1, verseEnd: 8 },
    },
    {
      year: 23, label: { en: "Mark 10:13-16", es: "Marcos 10:13-16" },
      img: "/life/21-children.jpg",
      imgW: 640, imgH: 488,
      caption: "Unless you become like children. — Gebhard Fugel, 1932",
      title: { en: "Jesus Blesses the Children", es: "Jesús bendice a los niños" },
      body: {
        en: "People bring their children to Jesus so that he may bless them, but the disciples try to turn them away. Jesus tells the disciples to let the children come to him, teaching that the Kingdom of God belongs to those who receive it with childlike trust. He then embraces and blesses the children.",
        es: "Llevan niños a Jesús para que los bendiga, pero los discípulos quieren apartarlos. Jesús les dice que dejen a los niños acercarse a él, y enseña que el reino de Dios es de quienes lo reciben con la confianza de un niño. Después los abraza y los bendice.",
      },
      scripture: { slug: "mark", chapter: 10, verse: 13, verseEnd: 16 },
    },
    {
      year: 24, label: { en: "John 11:1-53", es: "Juan 11:1-53" },
      img: "/life/20-lazarus.jpg",
      imgW: 640, imgH: 507,
      caption: "The resurrection of Lazarus — Gebhard Fugel, 1911",
      title: { en: "Jesus Raises Lazarus from the Dead", es: "Jesús resucita a Lázaro" },
      body: {
        en: "Jesus arrives in Bethany after his friend Lazarus has been dead for four days. Moved by the grief of Lazarus’s family, Jesus weeps before approaching the tomb. He commands Lazarus to come out, restoring him to life. This extraordinary miracle leads some religious authorities to begin plotting Jesus’ death.",
        es: "Jesús llega a Betania cuando su amigo Lázaro lleva cuatro días muerto. Conmovido por el dolor de la familia, llora antes de acercarse al sepulcro. Manda a Lázaro salir y lo devuelve a la vida. Este milagro extraordinario lleva a algunas autoridades religiosas a empezar a tramar su muerte.",
      },
      scripture: { slug: "john", chapter: 11, verse: 1, verseEnd: 53 },
    },
    {
      year: 25, label: { en: "Matthew 21:1-11", es: "Mateo 21:1-11" },
      img: "/life/22-entry-palms.jpg",
      imgW: 640, imgH: 490,
      caption: "The Entry into Jerusalem — Gebhard Fugel, 1933",
      title: { en: "The entry into Jerusalem", es: "La entrada en Jerusalén" },
      body: {
        en: "He comes into the city on a donkey while the crowd spreads cloaks and branches and cries Hosanna. Within days he is arrested, condemned and crucified.",
        es: "Entra en la ciudad sobre un asno mientras la multitud extiende mantos y ramos y grita Hosanna. A los pocos días es arrestado, condenado y crucificado.",
      },
      scripture: { slug: "matthew", chapter: 21, verse: 1, verseEnd: 11 },
    },
    {
      year: 26, label: { en: "Luke 22:14-20", es: "Lucas 22:14-20" },
      img: "/life/23-supper-lords.jpg",
      imgW: 640, imgH: 489,
      caption: "The Lord’s Supper — Gebhard Fugel, 1937",
      title: { en: "The Last Supper", es: "La Última Cena" },
      body: {
        en: "On the night before he suffers he takes bread, blesses it and says: this is my body. He gives the chalice as his blood of the new covenant and tells them to do this in memory of him.",
        es: "La noche antes de padecer toma el pan, lo bendice y dice: esto es mi cuerpo. Da el cáliz como su sangre de la nueva alianza y les manda hacerlo en memoria suya.",
      },
      scripture: { slug: "luke", chapter: 22, verse: 14, verseEnd: 20 },
    },
    {
      year: 27, label: { en: "Matthew 26:36-46", es: "Mateo 26:36-46" },
      img: "/life/24-gethsemane-prayer.jpg",
      imgW: 640, imgH: 851,
      caption: "Not my will, but yours be done. — Gebhard Fugel, 1938",
      title: { en: "Jesus Prays in the Garden of Gethsemane", es: "Jesús ora en el huerto de Getsemaní" },
      body: {
        en: "After the Last Supper, Jesus goes with his disciples to the Garden of Gethsemane to pray. Knowing that his suffering and death are approaching, he experiences deep sorrow and asks God the Father if he might be spared what is to come. Nevertheless, he submits completely to his Father's will. His anguish is so intense that his sweat becomes like drops of blood falling to the ground. Meanwhile, his disciples repeatedly fall asleep despite his request that they remain awake and pray.",
        es: "Después de la Última Cena, Jesús va con sus discípulos al huerto de Getsemaní a orar. Sabiendo que se acercan su pasión y su muerte, siente una tristeza profunda y pide al Padre que, si es posible, le ahorre lo que viene. Aun así, se somete por completo a la voluntad de su Padre. Su angustia es tan intensa que su sudor se vuelve como gotas de sangre que caen a tierra. Mientras tanto, sus discípulos se duermen una y otra vez, aunque les ha pedido velar y orar.",
      },
      scripture: { slug: "matthew", chapter: 26, verse: 36, verseEnd: 46 },
    },
    {
      year: 28, label: { en: "Matthew 26:47-56", es: "Mateo 26:47-56" },
      title: { en: "Jesus Is Betrayed and Arrested", es: "Jesús es entregado y arrestado" },
      body: {
        en: "While Jesus is in the Garden of Gethsemane, Judas arrives with an armed crowd sent by the religious authorities. Judas identifies Jesus with a kiss, signaling the men to arrest him. Peter draws his sword and cuts off a servant’s ear, but Jesus heals the man and allows himself to be arrested. His disciples abandon him and flee.",
        es: "Mientras Jesús está en el huerto de Getsemaní, Judas llega con gente armada enviada por las autoridades religiosas. Judas lo señala con un beso para que lo prendan. Pedro saca la espada y corta la oreja a un criado, pero Jesús lo cura y se deja arrestar. Sus discípulos lo abandonan y huyen.",
      },
      scripture: { slug: "matthew", chapter: 26, verse: 47, verseEnd: 56 },
    },
    {
      year: 29, label: { en: "Matthew 26:57-68", es: "Mateo 26:57-68" },
      img: "/life/25-trial.jpg",
      imgW: 640, imgH: 489,
      caption: "Jesus is questioned by the high priest — Gebhard Fugel, 1933",
      title: { en: "Jesus Is Questioned by the High Priest", es: "Jesús es interrogado por el sumo sacerdote" },
      body: {
        en: "After his arrest, Jesus is brought before Caiaphas, the high priest, and the Jewish council. Witnesses make accusations against him, but Jesus initially remains silent. When Caiaphas asks whether he is the Messiah, the Son of God, Jesus acknowledges his identity. The council declares him guilty of blasphemy and deserving of death.",
        es: "Después del arresto, Jesús comparece ante Caifás, el sumo sacerdote, y el consejo judío. Los testigos lo acusan, pero Jesús al principio calla. Cuando Caifás le pregunta si es el Mesías, el Hijo de Dios, Jesús reconoce quién es. El consejo lo declara culpable de blasfemia y reo de muerte.",
      },
      scripture: { slug: "matthew", chapter: 26, verse: 57, verseEnd: 68 },
    },
    {
      year: 30, label: { en: "Matthew 27:11-26", es: "Mateo 27:11-26" },
      img: "/life/26-pilate.jpg",
      imgW: 640, imgH: 375,
      caption: "The Way of the Cross, first station — Gebhard Fugel",
      title: { en: "Pilate Condemns Jesus to Death", es: "Pilato condena a muerte a Jesús" },
      body: {
        en: "Jesus is brought before Pontius Pilate, the Roman governor, who questions him but finds no justification for executing him. Despite his doubts, Pilate gives in to pressure from the crowd. He publicly washes his hands in an attempt to deny responsibility and orders Jesus handed over to be crucified.",
        es: "Jesús comparece ante Poncio Pilato, el gobernador romano, que lo interroga y no halla motivo para ejecutarlo. A pesar de sus dudas, Pilato cede a la presión de la multitud. Se lava las manos en público para negar su responsabilidad y manda entregarlo para ser crucificado.",
      },
      scripture: { slug: "matthew", chapter: 27, verse: 11, verseEnd: 26 },
    },
    {
      year: 31, label: { en: "Matthew 27:27-31", es: "Mateo 27:27-31" },
      img: "/life/27-scourged.jpg",
      imgW: 640, imgH: 709,
      caption: "Jesus mocked — Gebhard Fugel, 1911",
      title: { en: "Scourged and crowned with thorns", es: "Azotado y coronado de espinas" },
      body: {
        en: "The soldiers scourge him, put a crown of thorns on his head and a reed in his hand, and kneel to mock him as king of the Jews.",
        es: "Los soldados lo azotan, le ponen una corona de espinas y una caña en la mano, y se arrodillan para burlarse de él como rey de los judíos.",
      },
      scripture: { slug: "matthew", chapter: 27, verse: 27, verseEnd: 31 },
    },
    {
      year: 32, label: { en: "Luke 23:26-32", es: "Lucas 23:26-32" },
      img: "/life/28-cross.jpg",
      imgW: 640, imgH: 366,
      caption: "The Way of the Cross — Gebhard Fugel",
      title: { en: "Jesus Carries His Cross", es: "Jesús carga con su cruz" },
      body: {
        en: "After being condemned to death, Jesus is led toward Golgotha, where he will be crucified. As he carries his cross, the Roman soldiers force Simon of Cyrene, a man passing by, to help carry it behind him. Along the way, women of Jerusalem mourn for Jesus, but he turns to them and warns them of the suffering that will come upon their city.",
        es: "Condenado a muerte, Jesús es llevado hacia el Gólgota, donde será crucificado. Mientras carga con su cruz, los soldados romanos obligan a Simón de Cirene, que pasaba por allí, a llevarla detrás de él. Por el camino, unas mujeres de Jerusalén lloran por Jesús, pero él se vuelve hacia ellas y les advierte del sufrimiento que caerá sobre su ciudad.",
      },
      scripture: { slug: "luke", chapter: 23, verse: 26, verseEnd: 32 },
    },
    {
      year: 33, label: { en: "John 19:17-30", es: "Juan 19:17-30" },
      img: "/life/29-crucifixion-station12.jpg",
      imgW: 640, imgH: 366,
      caption: "The Way of the Cross, twelfth station \u2014 Gebhard Fugel",
      title: { en: "Jesus Is Crucified", es: "Jesús es crucificado" },
      body: {
        en: "Jesus is taken to Golgotha, where he is crucified between two other condemned men. While suffering on the cross, he entrusts his mother, Mary, to the care of the disciple whom he loves. Before dying, Jesus declares, “It is finished,” signifying the completion of his mission to redeem humanity through his sacrifice.",
        es: "Jesús es llevado al Gólgota, donde lo crucifican entre otros dos condenados. Desde la cruz confía su madre, María, al discípulo a quien amaba. Antes de morir dice: «Todo está cumplido», señalando que ha llevado a término su misión de redimir a los hombres con su sacrificio.",
      },
      scripture: { slug: "john", chapter: 19, verse: 17, verseEnd: 30 },
    },
    {
      year: 34, label: { en: "Matthew 27:57-61", es: "Mateo 27:57-61" },
      title: { en: "The burial", es: "La sepultura" },
      body: {
        en: "Joseph of Arimathea takes the body down, wraps it in clean linen and lays it in a new tomb. A stone is rolled across the entrance and sealed.",
        es: "José de Arimatea baja el cuerpo, lo envuelve en una sábana limpia y lo pone en un sepulcro nuevo. Se cierra la entrada con una piedra y se sella.",
      },
      scripture: { slug: "matthew", chapter: 27, verse: 57, verseEnd: 61 },
    },
    {
      year: 35, label: { en: "Matthew 28:1-10", es: "Mateo 28:1-10" },
      img: "/life/30-resurrection.jpg",
      imgW: 640, imgH: 804,
      caption: "The Resurrection — Gebhard Fugel, 1911",
      title: { en: "Jesus Rises from the Dead", es: "Jesús resucita de entre los muertos" },
      body: {
        en: "On the third day after his death, Jesus rises from the dead, triumphing over sin and death. When women visit his tomb, they find the stone rolled away and an angel who announces that Jesus has risen, fulfilling what he had foretold about his Resurrection.",
        es: "Al tercer día después de su muerte, Jesús resucita, venciendo al pecado y a la muerte. Cuando unas mujeres van al sepulcro, encuentran la piedra removida y un ángel que anuncia que Jesús ha resucitado, cumpliendo lo que él mismo había anunciado.",
      },
      scripture: { slug: "matthew", chapter: 28, verse: 1, verseEnd: 10 },
    },
    {
      year: 36, label: { en: "John 20:11-18", es: "Juan 20:11-18" },
      img: "/life/31-magdalene.jpg",
      imgW: 640, imgH: 894,
      caption: "The Risen Jesus and Mary — Gebhard Fugel, 1931",
      title: { en: "Jesus Appears to Mary Magdalene", es: "Jesús se aparece a María Magdalena" },
      body: {
        en: "Mary Magdalene stands weeping outside Jesus' empty tomb, believing that someone has taken his body. When the risen Jesus appears before her, she initially mistakes him for the gardener. She recognizes him only when he calls her by name. Jesus then instructs her to tell his disciples that he is returning to his Father. Mary goes to the disciples and announces that she has seen the risen Lord.",
        es: "María Magdalena llora junto al sepulcro vacío de Jesús, creyendo que alguien se ha llevado su cuerpo. Cuando el Señor resucitado se le aparece, al principio lo confunde con el hortelano. Solo lo reconoce cuando él la llama por su nombre. Entonces Jesús le encarga decir a sus discípulos que sube a su Padre. María va y les anuncia que ha visto al Señor resucitado.",
      },
      scripture: { slug: "john", chapter: 20, verse: 11, verseEnd: 18 },
    },
    {
      year: 37, label: { en: "Luke 24:13-35", es: "Lucas 24:13-35" },
      img: "/life/32-emmaus.jpg",
      imgW: 640, imgH: 639,
      caption: "The journey to Emmaus — Gebhard Fugel, 1911",
      title: { en: "The road to Emmaus", es: "El camino de Emaús" },
      body: {
        en: "He walks with two disciples who do not know him and opens the scriptures to them. They recognise him in the breaking of the bread.",
        es: "Camina con dos discípulos que no lo reconocen y les explica las Escrituras. Lo reconocen al partir el pan.",
      },
      scripture: { slug: "luke", chapter: 24, verse: 13, verseEnd: 35 },
    },
    {
      year: 38, label: { en: "John 20:24-29", es: "Juan 20:24-29" },
      img: "/life/33-thomas.jpg",
      imgW: 640, imgH: 487,
      caption: "Doubting Thomas — Gebhard Fugel, 1932",
      title: { en: "Jesus Appears to Thomas", es: "Jesús se aparece a Tomás" },
      body: {
        en: "Thomas, one of the twelve apostles, refuses to believe the other disciples’ testimony that Jesus has risen from the dead. He insists that he must see and touch Jesus’ wounds to believe. A week later, Jesus appears before Thomas and invites him to examine his wounds. Thomas responds with a declaration of faith: “My Lord and my God!”",
        es: "Tomás, uno de los doce apóstoles, se niega a creer el testimonio de los demás discípulos de que Jesús ha resucitado. Dice que necesita ver y tocar sus llagas para creer. Ocho días después Jesús se presenta ante Tomás y lo invita a examinar sus llagas. Tomás responde con una declaración de fe: «¡Señor mío y Dios mío!».",
      },
      scripture: { slug: "john", chapter: 20, verse: 24, verseEnd: 29 },
    },
    {
      year: 39, label: { en: "Matthew 28:16-20", es: "Mateo 28:16-20" },
      title: { en: "The Great Commission", es: "El envío a las naciones" },
      body: {
        en: "On a mountain in Galilee he sends them to all nations, to baptize in the name of the Father and of the Son and of the Holy Spirit. He promises to be with them to the end of the world.",
        es: "En un monte de Galilea los envía a todas las naciones, a bautizar en el nombre del Padre y del Hijo y del Espíritu Santo. Les promete estar con ellos hasta el fin del mundo.",
      },
      scripture: { slug: "matthew", chapter: 28, verse: 16, verseEnd: 20 },
    },
    {
      year: 40, label: { en: "Acts 1:6-11", es: "Hechos 1:6-11" },
      img: "/life/34-ascension.jpg",
      imgW: 640, imgH: 973,
      caption: "Ascension — Gebhard Fugel, 1911",
      title: { en: "The Ascension", es: "La Ascensión" },
      body: {
        en: "Forty days after rising he leads them out and is taken up, and a cloud receives him out of their sight. Two angels tell them he will come back the same way.",
        es: "Cuarenta días después de resucitar los lleva fuera y es elevado, y una nube lo oculta a sus ojos. Dos ángeles les dicen que volverá del mismo modo.",
      },
      scripture: { slug: "acts", chapter: 1, verse: 6, verseEnd: 11 },
    },
  ],
}

export default LIFE_TOPIC
