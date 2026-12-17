'use strict';
(async function loadEditor(editorSource) {
'use strict';
const $=id=>document.getElementById(id), $$=s=>[...document.querySelectorAll(s)];
const D=JSON.parse($('dataset').textContent), keys=Object.keys(D.profiles), clone=x=>JSON.parse(JSON.stringify(x));
const paperCss=document.querySelector('style').textContent,paperData=$('dataset').textContent,paperCode=editorSource;
const projectSeed=JSON.parse($('projectSeed').textContent);
const onPi=location.pathname==='/editor'&&/^https?:$/.test(location.protocol);
let hub=onPi?await hubRequest(''):null;
const piDraft='paperboardPi.draft.v1';
if(onPi){
 const draft=JSON.parse(sessionStorage.getItem(piDraft)||'null');
 projectSeed.state=draft&&draft.version===hub.version?draft.project:hub.project;
 document.body.classList.add('onPi')
}
const cleanPage="\u003c!DOCTYPE html>\n\u003chtml lang=\"en\">\u003chead>\u003cmeta charset=\"utf-8\">\u003cmeta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n\u003ctitle>Paperboard · Layout editor\u003c/title>\n\u003cstyle>@@CSS@@\u003c/style>\u003c/head>\u003cbody class=\"desk\">\n\u003cheader id=\"appHeader\">\u003cdiv>\u003cdiv class=\"identity\">\u003cspan class=\"brand\">\u003csvg viewBox=\"0 0 40 40\" aria-hidden=\"true\">\u003crect x=\"1\" y=\"1\" width=\"38\" height=\"38\" rx=\"10\" fill=\"#0c3733\"/>\u003cpath d=\"M9 25V11H26L31 16V29H9Z\" fill=\"#f5f6f2\"/>\u003cpath d=\"M10 25L17 18 22 23 26 20 30 25Z\" fill=\"#0c3733\"/>\u003ccircle cx=\"24\" cy=\"16\" r=\"2.6\" fill=\"#ea854a\"/>\u003c/svg>Paperboard\u003c/span>\u003cspan class=\"slash\">/\u003c/span>\u003cspan class=\"pageName\">Layout editor\u003c/span>\u003c/div>\n\u003cdiv class=\"row\">\u003cbutton id=\"displayBtn\" class=\"bordered\" aria-label=\"Global settings\">Display\u003c/button>\u003cbutton type=\"button\" id=\"demoBtn\" class=\"status\">Sample data\u003c/button>\u003cbutton id=\"projectBtn\" aria-label=\"Project files and dashboards\" class=\"bordered\" data-ico=\"folderAdd\">\u003cspan>Project\u003c/span>\u003c/button>\u003cbutton id=\"screenBtn\" class=\"bordered\" aria-label=\"Screen output\" data-ico=\"monitor\">\u003cspan>Screen\u003c/span>\u003c/button>\u003cbutton data-act=\"export\" class=\"bordered\" id=\"exportBtn\" data-ico=\"download\">Save PNG\u003c/button>\u003cbutton class=\"primary\" data-act=\"rotation\" aria-label=\"Rotation\" data-ico=\"repeat\">\u003cspan>Rotation\u003c/span>\u003c/button>\u003c/div>\u003c/div>\u003c/header>\n\u003cmain id=\"bench\">\n\u003cdiv class=\"tools\">\u003cdiv class=\"row\">\u003ch1>\u003cbutton id=\"profilesBtn\" aria-haspopup=\"dialog\" aria-label=\"Browse dashboards\" title=\"Browse all dashboards\">\u003cspan id=\"title\">\u003c/span>\u003cspan class=\"picker-mark\" data-ico=\"down\">\u003c/span>\u003c/button>\u003c/h1>\u003cbutton class=\"icon\" data-act=\"prev\" data-ico=\"prev\" aria-label=\"Previous dashboard\">\u003c/button>\u003cbutton class=\"icon\" data-act=\"next\" data-ico=\"next\" aria-label=\"Next dashboard\">\u003c/button>\u003cbutton id=\"include\" aria-pressed=\"true\" title=\"Toggle rotation\">\u003c/button>\u003c/div>\n\u003cdiv class=\"row\">\u003cbutton data-ico=\"undo\" class=\"icon\" data-act=\"undo\" aria-label=\"Undo\">\u003c/button>\u003cbutton data-ico=\"redo\" class=\"icon\" data-act=\"redo\" aria-label=\"Redo\">\u003c/button>\u003cspan class=\"div\">\u003c/span>\n\u003cbutton data-ico=\"reset\" data-act=\"reset\" title=\"Reset this layout\">\u003cspan class=\"optional\">Reset\u003c/span>\u003c/button>\n\u003cbutton data-ico=\"expand\" class=\"icon\" data-act=\"expand\" aria-label=\"Full screen\">\u003c/button>\n\u003cbutton id=\"stylesBtn\" data-ico=\"styles\" aria-label=\"Styles and style guide\">Styles\u003cspan id=\"themeWord\">\u003c/span>\u003c/button>\u003cdiv class=\"switch\">\u003cbutton data-act=\"edit\" data-ico=\"pencil\">Edit\u003c/button>\u003cbutton data-act=\"preview\" data-ico=\"eye\">Preview\u003c/button>\u003c/div>\u003c/div>\u003c/div>\n\u003cdiv id=\"deck\">\u003cdiv id=\"toast\" role=\"status\" hidden>\u003c/div>\u003cdiv id=\"mat\">\u003cbutton hidden id=\"popOut\" class=\"icon\" aria-label=\"Exit full screen\" data-ico=\"shrink\" data-act=\"expand\">\u003c/button>\n\u003cdiv id=\"bezel\">\u003cdiv id=\"face\">\u003ccanvas width=\"1360\" height=\"480\" id=\"paper\" aria-label=\"E-paper dashboard\">\u003c/canvas>\n\u003cdiv id=\"layer\">\u003c/div>\u003cdiv id=\"gaps\">\u003c/div>\u003cdiv id=\"grid\">\u003c/div>\u003cdiv id=\"target\" class=\"target\" hidden>\u003cspan>\u003c/span>\u003c/div>\u003c/div>\u003c/div>\u003c/div>\n\u003cdiv class=\"selection\" id=\"selected\">\u003cdiv id=\"dockNav\">\n \u003cdiv id=\"ctrl\" role=\"group\" aria-label=\"Editing tools\">\n  \u003cbutton id=\"editTileTab\" data-ico=\"pencil\" type=\"button\">Edit tile\u003c/button>\n  \u003cbutton data-act=\"replace\" data-ico=\"replace\">Widgets\u003c/button>\n  \u003cbutton data-act=\"picture\" data-ico=\"image\">Pictures\u003c/button>\n  \u003cbutton data-act=\"icon\" data-ico=\"star\">Icons\u003c/button>\n  \u003cbutton data-act=\"example\" data-ico=\"layers\">Examples\u003c/button>\n\n \u003c/div>\n \u003cdiv id=\"addGroup\">\u003cbutton data-act=\"add\" data-ico=\"plus\" class=\"bordered\">Add tile\u003c/button>\u003c/div>\n\u003c/div>\n\u003cdiv id=\"workContext\">\n \u003cdiv id=\"targetIdentity\">\n  \u003cdiv id=\"tileCrop\">\u003ccanvas id=\"inspect\">\u003c/canvas>\u003c/div>\n  \u003cbutton id=\"targetPicker\" aria-haspopup=\"listbox\" title=\"Select a tile\">\n   \u003cspan id=\"tagIcon\">\u003c/span>\n   \u003cspan class=\"targetDesc\">\u003cspan id=\"targetLabel\">Selected tile\u003c/span>\u003cstrong id=\"tagName\">\u003c/strong>\u003csmall id=\"desc\">\u003c/small>\u003c/span>\n   \u003cspan data-ico=\"down\">\u003c/span>\n  \u003c/button>\n  \u003cselect id=\"tileSelect\" aria-label=\"Choose a tile on this dashboard\">\u003c/select>\n \u003c/div>\n \u003cdiv id=\"editActions\">\n  \u003cbutton id=\"metricsBtn\" type=\"button\">Readings\u003c/button>\n  \u003cbutton data-act=\"label\" id=\"nameBtn\" data-ico=\"type\">Rename\u003c/button>\n  \u003cbutton id=\"partBtn\" data-ico=\"styles\" aria-label=\"Style selected tile\">Tile style\u003c/button>\n  \u003cbutton data-act=\"size\" data-ico=\"size\">Size &amp; position\u003c/button>\n  \u003cbutton data-act=\"swap\" data-ico=\"swap\">Swap\u003c/button>\n  \u003cbutton data-act=\"delete\" class=\"danger\" aria-label=\"Delete tile\" data-ico=\"trash\">Delete\u003c/button>\n \u003c/div>\n \u003cdiv id=\"applyActions\" hidden>\u003cdiv id=\"intent\" role=\"group\" aria-label=\"Apply library item\">\u003c/div>\u003cspan id=\"intentNote\">\u003c/span>\u003c/div>\n \u003cbutton id=\"dockBack\" data-ico=\"close\" class=\"icon\" hidden aria-label=\"Return to edit tile\">\u003c/button>\n \u003cbutton id=\"detailAdvice\" hidden>\u003c/button>\n\u003c/div>\n\u003c/div>\u003cdiv id=\"previewBar\" hidden>\u003cspan id=\"previewText\">\u003c/span>\u003cdiv class=\"cluster\">\u003cbutton data-act=\"play\" data-ico=\"play\">Play\u003c/button>\u003cbutton data-act=\"edit\" data-ico=\"pencil\">Edit\u003c/button>\u003c/div>\u003c/div>\n\u003cdialog id=\"styler\" aria-labelledby=\"styleTitle\">\n \u003cdiv class=\"st-shell\">\n  \u003cheader class=\"st-head\">\n   \u003ch2 id=\"styleTitle\">\u003cspan id=\"studioIcon\">\u003c/span>Styles\u003c/h2>\n   \u003cdiv id=\"stTabs\" role=\"group\" aria-label=\"Appearance\">\n    \u003cbutton data-sttab=\"themes\">Themes\u003c/button>\u003cbutton data-sttab=\"controls\">Customize\u003c/button>\u003cbutton data-sttab=\"guide\">Style guide\u003c/button>\n   \u003c/div>\n   \u003cbutton id=\"stClose\" class=\"icon\" aria-label=\"Cancel styling\" data-ico=\"close\">\u003c/button>\n  \u003c/header>\n  \u003cdiv class=\"st-body\">\n   \u003cdiv class=\"st-demo\">\n    \u003cdiv class=\"st-caption\">\u003cb id=\"stPreviewName\">\u003c/b>\u003cbutton id=\"stCompare\" aria-pressed=\"false\" data-ico=\"compare\">Before\u003c/button>\u003c/div>\n    \u003cdiv id=\"stFrame\">\u003cdiv id=\"stSurface\">\u003ccanvas width=\"1360\" height=\"480\" id=\"stPreview\" aria-label=\"Style preview\">\u003c/canvas>\u003cdiv id=\"stHits\">\u003c/div>\u003c/div>\u003c/div>\n    \u003cdiv id=\"stStatus\">\u003c/div>\u003cbutton id=\"stModeNote\" aria-pressed=\"false\">Preview global settings\u003c/button>\n    \u003cbutton id=\"stGo\" class=\"bordered\" hidden>\u003c/button>\n    \u003ccanvas id=\"stCrop\" hidden aria-label=\"Selected tile\">\u003c/canvas>\n   \u003c/div>\n   \u003cdiv class=\"st-picks\">\n    \u003cdiv class=\"st-line\">\u003ch3 id=\"stGalleryTitle\">Themes\u003c/h3>\u003csmall id=\"stGalleryLabel\">\u003c/small>\u003c/div>\n    \u003cdiv id=\"stGallery\">\u003c/div>\n   \u003c/div>\n   \u003caside id=\"stProps\">\n    \u003cdiv id=\"stDescription\">\u003c/div>\n    \u003cdiv id=\"stForm\" hidden>\n     \u003cdiv class=\"st-line\">\u003ch3>Customize\u003c/h3>\u003cbutton id=\"stReset\" data-ico=\"reset\">Reset\u003c/button>\u003c/div>\n     \u003cdiv id=\"stFields\">\u003c/div>\n     \u003cform id=\"stKeep\">\u003clabel for=\"stFavourite\">Reuse this style\u003c/label>\u003cdiv>\u003cinput type=\"text\" id=\"stFavourite\" maxlength=\"32\" required placeholder=\"Style name\">\u003cbutton class=\"bordered\">Save\u003c/button>\u003c/div>\u003c/form>\n     \u003cdiv id=\"stFeedback\" role=\"status\">\u003c/div>\n    \u003c/div>\n   \u003c/aside>\n  \u003c/div>\n  \u003cdiv class=\"st-foot\">\n   \u003cdiv class=\"st-scope\">\u003clabel for=\"stScope\">Apply to\u003c/label>\u003cselect id=\"stScope\">\u003c/select>\u003c/div>\n   \u003cspan id=\"stNote\">\u003c/span>\n   \u003cbutton class=\"bordered\" id=\"stCancel\">Cancel\u003c/button>\u003cbutton class=\"primary\" id=\"stApply\">Apply style\u003c/button>\n  \u003c/div>\n \u003c/div>\n\u003c/dialog>\n\u003cdialog id=\"screenDialog\" aria-labelledby=\"screenTitle\">\n \u003cdiv class=\"dd-head\">\u003ch2 id=\"screenTitle\">Screen output\u003c/h2>\u003cbutton id=\"screenClose\" class=\"icon\" data-ico=\"close\" aria-label=\"Close screen output\">\u003c/button>\u003c/div>\n \u003cdiv class=\"out-wrap\">\n  \u003cdiv class=\"out-view\">\n   \u003cdiv class=\"dd-line\">\u003cb id=\"outName\">\u003c/b>\u003csmall id=\"outDim\">1360 × 480 · 1-bit\u003c/small>\u003c/div>\n   \u003cimg id=\"outPreview\" alt=\"Rendered screen without editor controls\">\n   \u003cdiv class=\"dd-line\">\u003clabel for=\"outSource\">Source\u003c/label>\u003cselect id=\"outSource\">\u003c/select>\u003c/div>\n   \u003csmall id=\"outCaption\">\u003c/small>\n  \u003c/div>\n  \u003cdiv class=\"out-actions\">\n   \u003cbutton class=\"out-card\" id=\"outPNG\" data-ico=\"download\">\u003cspan>\u003cb>Save image\u003c/b>\u003csmall id=\"outBytes\">Compact PNG · Current frame only\u003c/small>\u003c/span>\u003c/button>\n   \u003cbutton class=\"out-card\" id=\"outHTML\" data-ico=\"code\">\u003cspan>\u003cb>Save screen page\u003c/b>\u003csmall id=\"outPageText\">An offline HTML file with only the rendered image.\u003c/small>\u003c/span>\u003c/button>\n   \u003cbutton class=\"out-card\" id=\"outMirror\" data-ico=\"repeat\">\u003cspan>\u003cb id=\"outAction\">Keep a PNG updated\u003c/b>\u003csmall id=\"outMirrorText\">Choose a file to update while this tab is open.\u003c/small>\u003c/span>\u003c/button>\n   \u003cdiv id=\"outStatus\" role=\"status\">\u003c/div>\n  \u003c/div>\n \u003c/div>\n \u003cdiv class=\"out-help\">\n  \u003ch3>Use in another app\u003c/h3>\n  \u003cp>Save the screen page beside your app and embed it. For a changing image, keep a PNG updated in your app’s local folder or use the optional screen feed.\u003c/p>\n  \u003cdiv class=\"dd-line\">\u003cselect id=\"outExample\" aria-label=\"Integration example\">\u003coption value=\"html\">Offline HTML\u003c/option>\u003coption value=\"file\">Image file\u003c/option>\u003coption value=\"api\">Local feed\u003c/option>\u003coption value=\"view\">Live viewer\u003c/option>\u003c/select>\u003cbutton class=\"bordered\" id=\"outCopy\" data-ico=\"copy\">Copy code\u003c/button>\u003c/div>\n  \u003ctextarea id=\"outCode\" readonly aria-label=\"Embed code\" rows=\"2\" spellcheck=\"false\">\u003c/textarea>\n  \u003csmall id=\"outNote\">\u003c/small>\n  \u003csmall class=\"out-privacy\">Anyone with the output can see its displayed readings. The project, other dashboards and integration settings stay out of the file.\u003c/small>\n \u003c/div>\n\u003c/dialog>\n\u003cdialog id=\"assetDialog\" aria-labelledby=\"assetTitle\">\n \u003cdiv class=\"dd-head\">\u003ch2 id=\"assetTitle\">Choose a picture\u003c/h2>\u003cbutton id=\"assetClose\" type=\"button\" class=\"icon\" aria-label=\"Close assets\" data-ico=\"close\">\u003c/button>\u003c/div>\n \u003cdiv id=\"assetLabelArea\">\u003clabel for=\"assetLabel\">Reading label\u003c/label>\u003cinput maxlength=\"30\" id=\"assetLabel\" type=\"text\" list=\"assetNames\" autocomplete=\"off\">\u003cdatalist id=\"assetNames\">\u003c/datalist>\u003c/div>\n \u003cdiv id=\"assetBar\">\u003cselect id=\"assetCat\" aria-label=\"Category\">\u003c/select>\u003cinput type=\"search\" id=\"assetSearch\" aria-label=\"Search assets\" placeholder=\"Search all\">\u003c/div>\n \u003cdiv id=\"assetGrid\">\u003c/div>\n \u003cdiv class=\"dd-actions\">\u003cbutton id=\"assetReset\">Use default\u003c/button>\u003cbutton id=\"assetCancel\" class=\"bordered\">Cancel\u003c/button>\u003cbutton id=\"assetApply\" class=\"primary\">Use selection\u003c/button>\u003c/div>\n\u003c/dialog>\n\u003cdialog id=\"metricsDialog\" aria-labelledby=\"mTitle\">\n \u003cdiv id=\"mBody\">\n  \u003cdiv class=\"dd-head\">\u003ch2 id=\"mTitle\">Tile readings\u003c/h2>\u003cspan id=\"mSource\">\u003c/span>\u003cbutton class=\"icon\" id=\"mClose\" data-ico=\"close\" aria-label=\"Close readings\">\u003c/button>\u003c/div>\n  \u003cdiv id=\"mPane\">\n   \u003csection id=\"mLeft\">\n    \u003cdiv id=\"mProof\">\n     \u003cdiv class=\"m-line\">\u003cb id=\"mPreviewName\">Preview\u003c/b>\u003cspan id=\"mDim\">\u003c/span>\u003c/div>\n     \u003cdiv id=\"mMount\">\u003ccanvas id=\"mPreview\">\u003c/canvas>\u003c/div>\n     \u003cbutton id=\"mOverride\" hidden>Using global settings · Override for this tile\u003c/button>\n    \u003c/div>\n    \u003cdiv id=\"mTabs\">\u003cbutton data-mtab=\"choose\">Readings\u003c/button>\u003cbutton data-mtab=\"design\">Layout &amp; size\u003c/button>\u003c/div>\n    \u003cdiv id=\"mDesign\">\n     \u003cdiv class=\"m-line\">\u003ch3>Layout\u003c/h3>\u003cbutton id=\"mOrig\">Restore original\u003c/button>\u003c/div>\n     \u003cdiv id=\"mLayouts\">\n      \u003cbutton data-mformat=\"grid\">\u003csvg viewBox=\"0 0 34 22\">\u003cpath d=\"M2 2h12v7H2zM20 2h12v7H20zM2 13h12v7H2zM20 13h12v7H20z\"/>\u003c/svg>Grid\u003c/button>\n      \u003cbutton data-mformat=\"list\">\u003csvg viewBox=\"0 0 34 22\">\u003cpath d=\"M2 3h10m6 0h14M2 11h12m6 0h12M2 19h9m5 0h16\"/>\u003c/svg>List\u003c/button>\n      \u003cbutton data-mformat=\"focus\">\u003csvg viewBox=\"0 0 34 22\">\u003cpath d=\"M2 2h15v18H2zM22 3h10M22 11h10M22 19h10\"/>\u003c/svg>Spotlight\u003c/button>\n     \u003c/div>\n     \u003cdiv class=\"m-line\">\u003clabel for=\"mScale\">Value size\u003c/label>\u003coutput id=\"mSize\">\u003c/output>\u003c/div>\n     \u003cinput id=\"mScale\" type=\"range\" min=\"50\" max=\"135\" step=\"5\">\n     \u003cdiv class=\"m-line\">\u003clabel for=\"mArt\">Reading icons\u003c/label>\u003cselect id=\"mArt\">\u003coption value=\"smart\">Automatic\u003c/option>\u003coption value=\"large\">Illustrated\u003c/option>\u003coption value=\"off\">Hidden\u003c/option>\u003c/select>\u003c/div>\n     \u003clabel class=\"m-tick\">\u003cinput id=\"mCaption\" type=\"checkbox\"> Show reading labels\u003c/label>\n     \u003cdiv id=\"mMedia\">\n \u003cdiv class=\"m-line\">\u003clabel for=\"mPicture\">Picture\u003c/label>\u003cbutton class=\"bordered\" id=\"mPicture\">\u003cspan id=\"mPhotoTitle\">Choose picture\u003c/span>\u003cspan data-ico=\"image\">\u003c/span>\u003c/button>\u003c/div>\n \u003cdiv id=\"mPairControls\">\u003cdiv class=\"m-line\">\u003clabel for=\"mPosition\">Placement\u003c/label>\u003cselect id=\"mPosition\">\u003coption value=\"before\">Before readings\u003c/option>\u003coption value=\"after\">After readings\u003c/option>\u003coption value=\"off\">Hidden\u003c/option>\u003c/select>\u003c/div>\n \u003cdiv class=\"m-line\">\u003clabel for=\"mShare\">Picture share\u003c/label>\u003coutput id=\"mShareText\">\u003c/output>\u003c/div>\n \u003cinput id=\"mShare\" type=\"range\" min=\"20\" max=\"60\" step=\"5\">\u003c/div>\n \u003clabel class=\"m-tick\">\u003cinput id=\"mKeep\" type=\"checkbox\"> Keep tile settings\u003c/label>\n \u003csmall id=\"mFrom\">\u003c/small>\n\u003c/div>\n\u003csmall id=\"mExplain\">\u003c/small>\n    \u003c/div>\n   \u003c/section>\n   \u003csection id=\"mRight\">\n    \u003cdiv class=\"m-line\">\u003ch3 id=\"mListTitle\">On this tile\u003c/h3>\u003cbutton id=\"mClear\">Clear\u003c/button>\u003c/div>\n    \u003cdiv id=\"mList\">\u003c/div>\n    \u003cdiv class=\"m-line m-section\">\u003ch3>Available readings\u003c/h3>\u003cspan id=\"mCount\">\u003c/span>\u003c/div>\n    \u003cdiv id=\"mFilters\">\u003cselect id=\"mGroup\" aria-label=\"Reading category\">\u003c/select>\u003cinput id=\"mSearch\" aria-label=\"Search all readings\" type=\"search\" placeholder=\"Search all readings\" autocomplete=\"off\">\u003c/div>\n    \u003cdiv id=\"mPacks\">\u003cspan>Fill tile\u003c/span>\u003cbutton data-pack=\"1\">1\u003c/button>\u003cbutton data-pack=\"2\">2\u003c/button>\u003cbutton data-pack=\"4\">4\u003c/button>\u003cbutton data-pack=\"6\">6\u003c/button>\u003cbutton data-pack=\"8\">8\u003c/button>\u003c/div>\n    \u003cdiv id=\"fieldHint\">\u003cbutton id=\"seenList\" type=\"button\">Home Assistant\u003c/button>\u003cspan>Sample values. “Seen in HA” marks fields found on the household dashboards. No live connection.\u003c/span>\u003c/div>\u003cdiv id=\"mLibrary\">\u003c/div>\n   \u003c/section>\n  \u003c/div>\n  \u003cdiv class=\"dd-actions\">\u003cspan id=\"mInfo\" role=\"status\">\u003c/span>\u003cbutton class=\"bordered\" id=\"mCancel\">Cancel\u003c/button>\u003cbutton class=\"primary\" id=\"mApply\">Apply to tile\u003c/button>\u003c/div>\n \u003c/div>\n\u003c/dialog>\n\u003cdialog id=\"profileDialog\" aria-labelledby=\"profileTitle\">\n \u003cdiv class=\"dd-head\">\u003ch2 id=\"profileTitle\">Choose a dashboard\u003c/h2>\u003cbutton class=\"icon\" type=\"button\" id=\"profilesClose\" data-ico=\"close\" aria-label=\"Close dashboards\">\u003c/button>\u003c/div>\n \u003cdiv id=\"genreBar\" role=\"group\" aria-label=\"Dashboard categories\">\u003c/div>\u003cdiv id=\"profileCards\">\u003c/div>\n\u003c/dialog>\n\u003cdialog id=\"displayDialog\" aria-labelledby=\"displayTitle\">\n \u003cform id=\"displayForm\">\n  \u003cdiv class=\"dd-head\">\u003ch2 id=\"displayTitle\">Global settings\u003c/h2>\u003cbutton class=\"icon\" type=\"button\" id=\"ddClose\" aria-label=\"Close global settings\" data-ico=\"close\">\u003c/button>\u003c/div>\n  \u003cdiv id=\"ddTabs\" role=\"group\" aria-label=\"Settings\">\n   \u003cbutton data-dtab=\"paper\" type=\"button\" data-ico=\"moon\">Day & night\u003c/button>\n   \u003cbutton data-dtab=\"content\" type=\"button\" data-ico=\"list\">Content\u003c/button>\u003cbutton data-dtab=\"scale\" type=\"button\" data-ico=\"type\">Sizing\u003c/button>\n   \u003cbutton data-dtab=\"sample\" type=\"button\" data-ico=\"sliders\">Sample data\u003c/button>\n  \u003c/div>\n  \u003cdiv class=\"dd-content\">\n   \u003cdiv id=\"ddSample\">\n    \u003cdiv class=\"dd-line\">\u003cselect id=\"ddProfile\" aria-label=\"Preview dashboard\">\u003c/select>\u003cspan id=\"ddPill\">\u003c/span>\u003c/div>\n    \u003cdiv class=\"dd-panel\">\u003ccanvas width=\"1360\" height=\"480\" id=\"ddScreen\">\u003c/canvas>\u003c/div>\n    \u003cdiv id=\"ddCheck\">\u003cdiv class=\"dd-line\">\u003clabel for=\"ddSlider\">Preview time\u003c/label>\u003cbutton type=\"button\" id=\"ddNow\">Now\u003c/button>\u003coutput id=\"ddTime\">\u003c/output>\u003c/div>\u003cinput id=\"ddSlider\" type=\"range\" min=\"0\" max=\"1439\" step=\"1\">\u003cdiv class=\"dd-line\">\u003csmall>00:00\u003c/small>\u003csmall>12:00\u003c/small>\u003csmall>23:59\u003c/small>\u003c/div>\u003c/div>\n    \u003cdiv id=\"ddCallout\">\u003c/div>\n   \u003c/div>\n   \u003cdiv id=\"ddValues\">\n    \u003csection id=\"ddPaper\">\n     \u003ch3>Light and dark mode\u003c/h3>\n     \u003cdiv class=\"dd-choices\">\n      \u003cbutton type=\"button\" data-dmode=\"theme\" data-ico=\"styles\">Per style\u003c/button>\u003cbutton type=\"button\" data-dmode=\"paper\" data-ico=\"sun\">Light\u003c/button>\u003cbutton type=\"button\" data-dmode=\"night\" data-ico=\"moon\">Dark\u003c/button>\u003cbutton type=\"button\" data-dmode=\"schedule\" data-ico=\"clock\">Schedule\u003c/button>\n     \u003c/div>\n     \u003cdiv id=\"ddHours\">\n      \u003cdiv class=\"dd-pair\">\u003clabel>Dark from\u003cinput type=\"time\" step=\"60\" id=\"ddStart\">\u003c/label>\u003clabel>Until\u003cinput type=\"time\" step=\"60\" id=\"ddEnd\">\u003c/label>\u003c/div>\n      \u003clabel class=\"dd-line\">During the day\u003cselect id=\"ddDay\">\u003coption value=\"theme\">Follow style\u003c/option>\u003coption value=\"paper\">Always light\u003c/option>\u003c/select>\u003c/label>\n      \u003csmall id=\"ddZone\">\u003c/small>\n     \u003c/div>\n     \u003ch3>Everyday settings\u003c/h3>\n     \u003clabel class=\"dd-check\">\u003cinput type=\"checkbox\" id=\"ddLocal\">Use device time for clocks and dates\u003c/label>\n     \u003clabel class=\"dd-check\">\u003cinput type=\"checkbox\" id=\"ddHints\">Suggest tiles in open space\u003c/label>\n     \u003clabel class=\"dd-check\">\u003cinput type=\"checkbox\" id=\"ddPlay\">Start rotation when this file opens\u003c/label>\n    \u003c/section>\n    \u003csection id=\"ddContent\" hidden>\n \u003ch3>Content across dashboards\u003c/h3>\n \u003cp>Try a common layout without rewriting your tiles. Switch back to the saved choices at any time.\u003c/p>\n \u003clabel class=\"dd-line\">Original data tiles\u003cselect data-content=\"density\">\u003coption value=\"saved\">As designed\u003c/option>\u003coption value=\"auto\">Fit to available space\u003c/option>\u003coption value=\"2\">Two readings\u003c/option>\u003coption value=\"4\">Four readings\u003c/option>\u003coption value=\"6\">Six readings\u003c/option>\u003c/select>\u003c/label>\n \u003csmall>Applies to the original reading widgets. Charts, artwork and your own field selections stay intact.\u003c/small>\n \u003clabel class=\"dd-line\">Reading layout\u003cselect data-content=\"layout\">\u003coption value=\"saved\">Per tile\u003c/option>\u003coption value=\"grid\">Grid\u003c/option>\u003coption value=\"list\">List\u003c/option>\u003coption value=\"focus\">Spotlight\u003c/option>\u003c/select>\u003c/label>\n \u003clabel class=\"dd-line\">Reading labels\u003cselect data-content=\"labels\">\u003coption value=\"saved\">Per tile\u003c/option>\u003coption value=\"show\">Show\u003c/option>\u003coption value=\"hide\">Hide\u003c/option>\u003c/select>\u003c/label>\n \u003clabel class=\"dd-line\">Reading icons\u003cselect data-content=\"marks\">\u003coption value=\"saved\">Per tile\u003c/option>\u003coption value=\"smart\">Automatic\u003c/option>\u003coption value=\"large\">Illustrated\u003c/option>\u003coption value=\"off\">Hide\u003c/option>\u003c/select>\u003c/label>\n \u003ch3>Icons &amp; pictures\u003c/h3>\n \u003clabel class=\"dd-line\">Icon family\u003cselect data-content=\"family\">\u003coption value=\"auto\">As chosen\u003c/option>\u003coption value=\"classic\">Classic outlines\u003c/option>\u003coption value=\"illustrated\">Responsive\u003c/option>\u003coption value=\"none\">Hide icons\u003c/option>\u003c/select>\u003c/label>\n \u003csmall>Responsive icons follow their readings. Decorative icon tiles always keep their symbol.\u003c/small>\n \u003clabel class=\"dd-line\">Paired pictures\u003cselect data-content=\"pair\">\u003coption value=\"saved\">Per tile\u003c/option>\u003coption value=\"before\">Before readings\u003c/option>\u003coption value=\"after\">After readings\u003c/option>\u003coption value=\"off\">Hide pictures\u003c/option>\u003c/select>\u003c/label>\n \u003clabel class=\"dd-line\">Picture share\u003cselect data-content=\"share\">\u003coption value=\"saved\">Per tile\u003c/option>\u003coption value=\"25\">25%\u003c/option>\u003coption value=\"35\">35%\u003c/option>\u003coption value=\"45\">45%\u003c/option>\u003coption value=\"55\">55%\u003c/option>\u003c/select>\u003c/label>\n \u003csmall>Choose Keep tile settings in Readings to make an exception.\u003c/small>\n\u003c/section>\n\u003csection id=\"ddScale\" hidden>\n     \u003ch3>Size across all dashboards\u003c/h3>\n     \u003cp>Scale the contents of each tile. Text fits its available space.\u003c/p>\n     \u003cdiv class=\"dd-choices\">\u003cbutton type=\"button\" data-sizing=\"small\">Compact\u003c/button>\u003cbutton type=\"button\" data-sizing=\"normal\">Standard\u003c/button>\u003cbutton type=\"button\" data-sizing=\"large\">Larger\u003c/button>\u003c/div>\n     \u003cdiv id=\"ddSizes\">\u003c/div>\n     \u003csmall>Use Make room in the editor to shrink the grid and free up space for another tile.\u003c/small>\n    \u003c/section>\n    \u003csection id=\"ddData\" hidden>\n     \u003ch3>Try different readings\u003c/h3>\n     \u003cp>These are examples. Moving a slider updates the connected drawings and readings in this project.\u003c/p>\n     \u003cdiv id=\"ddDemos\" class=\"dd-choices\">\u003c/div>\n     \u003cdiv id=\"ddSun\">\u003cdiv class=\"dd-pair\">\u003clabel>Sunrise\u003cinput type=\"time\" step=\"60\" id=\"ddRise\">\u003c/label>\u003clabel>Sunset\u003cinput type=\"time\" step=\"60\" id=\"ddSet\">\u003c/label>\u003c/div>\u003csmall>Sample daylight hours for the sky clock and icons. Set sunrise earlier than sunset.\u003c/small>\u003c/div>\n     \u003cselect id=\"sampleJump\" aria-label=\"Filter sample data\">\u003c/select>\u003cdiv id=\"ddReadings\">\u003c/div>\n     \u003csmall>Range and print estimates are illustrative. Clocks and dates follow the time setting in Day &amp; night.\u003c/small>\n    \u003c/section>\n   \u003c/div>\n  \u003c/div>\n  \u003cdiv class=\"dd-actions\">\u003cbutton id=\"ddRestore\" type=\"button\" data-ico=\"reset\">Reset tab\u003c/button>\u003cspan id=\"ddMsg\" role=\"status\">\u003c/span>\u003cbutton class=\"bordered\" type=\"button\" id=\"ddCancel\">Cancel\u003c/button>\u003cbutton class=\"primary\" id=\"ddSave\">Save settings\u003c/button>\u003c/div>\n \u003c/form>\n\u003c/dialog>\n\u003cdialog id=\"roomDialog\" aria-labelledby=\"roomTitle\">\n \u003cform id=\"roomForm\">\n  \u003cdiv class=\"dd-head\">\u003ch2 id=\"roomTitle\">Make room\u003c/h2>\u003cbutton class=\"icon\" type=\"button\" id=\"roomClose\" data-ico=\"close\" aria-label=\"Close\">\u003c/button>\u003c/div>\n  \u003cp id=\"roomHint\">\u003c/p>\u003cdiv class=\"dd-panel\" id=\"roomPanel\">\u003ccanvas width=\"1360\" height=\"480\" id=\"roomScreen\">\u003c/canvas>\u003cspan id=\"roomSpot\">\u003c/span>\u003c/div>\n  \u003cdiv id=\"roomChoices\" class=\"dd-choices\">\u003cbutton data-edge=\"left\" type=\"button\">Left\u003c/button>\u003cbutton data-edge=\"right\" type=\"button\">Right\u003c/button>\u003cbutton data-edge=\"top\" type=\"button\">Top\u003c/button>\u003cbutton data-edge=\"bottom\" type=\"button\">Bottom\u003c/button>\u003c/div>\n  \u003clabel class=\"dd-line\">\u003cspan id=\"roomDim\">\u003c/span>\u003cselect id=\"roomSize\">\u003c/select>\u003c/label>\n  \u003csmall id=\"roomAdvice\" role=\"status\">\u003c/small>\n  \u003cdiv class=\"dd-actions\">\u003cbutton id=\"roomCancel\" type=\"button\" class=\"bordered\">Cancel\u003c/button>\u003cbutton id=\"roomOK\" class=\"primary\">Make room\u003c/button>\u003c/div>\n \u003c/form>\n\u003c/dialog>\n\u003csection hidden id=\"suggestions\">\u003c/section>\u003csection id=\"library\" hidden aria-label=\"Tile library\">\n \u003cdiv class=\"lib-tools\">\n  \u003cdiv id=\"catBar\">\u003cdiv id=\"categories\" role=\"group\" aria-label=\"Categories\">\u003c/div>\u003cbutton id=\"organize\" class=\"icon\" aria-label=\"Create or edit a category\" data-ico=\"folderAdd\">\u003cspan>Categories\u003c/span>\u003c/button>\u003c/div>\n  \u003cdiv class=\"lib-actions\">\n   \u003cinput type=\"search\" id=\"search\" placeholder=\"Search\" aria-label=\"Search library\" autocomplete=\"off\">\n   \u003cselect id=\"placement\" aria-label=\"How to apply the selection\">\u003c/select>\n   \u003cbutton class=\"bordered\" id=\"fitPicture\" hidden>Fill tile\u003c/button>\n   \u003cbutton class=\"bordered\" id=\"upload\" data-ico=\"upload\" aria-label=\"Import a picture\">Import\u003c/button>\n   \u003cbutton class=\"bordered\" id=\"saveExample\" data-ico=\"plus\" aria-label=\"Save selected tile as an example\" hidden>Save tile\u003c/button>\n   \u003cinput hidden id=\"photo\" type=\"file\" accept=\"image/jpeg,image/png,image/webp,image/avif\">\n   \u003cbutton data-act=\"close\" class=\"icon\" data-ico=\"close\" aria-label=\"Close library\">\u003c/button>\n  \u003c/div>\n \u003c/div>\n \u003cform id=\"titleForm\" hidden>\u003cinput id=\"customLabel\" aria-label=\"Custom name\" maxlength=\"40\" placeholder=\"Type a name\" autocomplete=\"off\">\u003cbutton class=\"primary\">Apply\u003c/button>\u003cbutton class=\"bordered\" type=\"button\" id=\"defaultName\">Reset name\u003c/button>\u003c/form>\n \u003cdiv id=\"gallery\" tabindex=\"0\" aria-label=\"Library choices\">\u003c/div>\n \u003cdiv id=\"libHelp\">\u003cspan id=\"instruction\">\u003c/span>\u003cspan id=\"numResults\">\u003c/span>\u003c/div>\n\u003c/section>\u003cdiv id=\"flyout\" hidden>\u003c/div>\n\u003cdialog id=\"groupEditor\" aria-labelledby=\"groupTitle\">\n \u003cform id=\"groupForm\">\n  \u003cdiv class=\"boxTitle\">\u003ch2 id=\"groupTitle\">Categories\u003c/h2>\u003cbutton class=\"icon\" type=\"button\" id=\"exitGroup\" data-ico=\"close\" aria-label=\"Cancel\">\u003c/button>\u003c/div>\n  \u003cdiv id=\"groupFields\">\u003cselect id=\"groupPick\" aria-label=\"Category to edit\">\u003c/select>\u003cinput type=\"text\" id=\"groupName\" required maxlength=\"30\" placeholder=\"Category name\" aria-label=\"Category name\">\u003c/div>\n  \u003cdiv id=\"groupTools\">\u003cinput type=\"search\" id=\"groupFilter\" aria-label=\"Filter items\" placeholder=\"Search\">\u003csmall id=\"groupResult\" aria-live=\"polite\">\u003c/small>\u003c/div>\n  \u003cdiv id=\"groupItems\">\u003c/div>\n  \u003cdiv class=\"boxTitle\">\u003cbutton class=\"danger\" type=\"button\" id=\"dropGroup\" hidden>Delete category\u003c/button>\u003cbutton class=\"primary\" id=\"saveGroup\">Save category\u003c/button>\u003c/div>\n \u003c/form>\n\u003c/dialog>\n\u003cdiv id=\"drawer\" hidden>\u003cdiv class=\"boxTitle\">\u003ch2 id=\"drawerTitle\">\u003c/h2>\u003cdiv class=\"row\">\u003cbutton data-act=\"close\" class=\"icon\" data-ico=\"close\" aria-label=\"Close panel\">\u003c/button>\u003c/div>\u003c/div>\u003cdiv id=\"options\">\u003c/div>\u003c/div>\n\u003c/div>\n\u003cdiv id=\"hintbar\">\u003cspan aria-live=\"polite\" id=\"hint\">\u003c/span>\u003cspan id=\"info\">1360 × 480  ·  10.85″  ·  1-bit\u003c/span>\u003c/div>\n\u003csection id=\"film\">\u003cdiv class=\"filmTitle\">\u003cdiv class=\"row\">\u003ch2>Dashboards\u003c/h2>\u003csmall id=\"layoutCount\">10 layouts\u003c/small>\u003cbutton class=\"bordered\" id=\"makeRoom\" data-ico=\"replace\">Make room\u003c/button>\u003c/div>\u003cdiv class=\"cluster\">\u003cbutton data-ico=\"prev\" class=\"icon\" data-act=\"back\" aria-label=\"Scroll dashboards left\">\u003c/button>\u003cbutton data-ico=\"next\" class=\"icon\" data-act=\"forward\" aria-label=\"Scroll dashboards right\">\u003c/button>\u003c/div>\u003c/div>\n\u003cdiv id=\"rail\">\u003c/div>\u003c/section>\n\u003cfooter>\u003cspan id=\"saved\">Offline editor · Changes stay in this browser\u003c/span>\u003cdiv class=\"cluster\">\u003cbutton data-act=\"export\" hidden id=\"exportBottom\" data-ico=\"download\">PNG\u003c/button>\u003cbutton data-act=\"rotation\" id=\"summary\">\u003c/button>\u003c/div>\u003c/footer>\n\u003c/main>\n\u003cdialog id=\"projectBox\" aria-labelledby=\"projectTitle\">\n \u003cdiv class=\"boxTitle\">\u003ch2 id=\"projectTitle\">Your project\u003c/h2>\u003cbutton class=\"icon\" data-ico=\"close\" id=\"closeProject\" aria-label=\"Close project menu\">\u003c/button>\u003c/div>\n \u003cp>Changes save in this browser. Download an editable copy to keep a version or continue on another device.\u003c/p>\n \u003cbutton id=\"projectScreen\" class=\"bordered\" data-ico=\"monitor\">Screen output\u003c/button>\n \u003cbutton class=\"primary\" id=\"saveProject\" data-ico=\"download\">Download editable HTML\u003c/button>\n \u003csmall>Includes all dashboards, pictures, custom styles and rotation settings. Open the file in a browser to keep editing. Readings are samples.\u003c/small>\n \u003cform id=\"newProfile\">\n  \u003ch3>Duplicate this dashboard\u003c/h3>\u003clabel for=\"copyName\">New dashboard name\u003c/label>\n  \u003cdiv class=\"row\">\u003cinput id=\"copyName\" type=\"text\" required maxlength=\"32\" autocomplete=\"off\">\u003cbutton class=\"bordered\" data-ico=\"copy\">Duplicate\u003c/button>\u003c/div>\n  \u003csmall>The copy starts outside your rotation.\u003c/small>\n  \u003cbutton type=\"button\" class=\"danger\" id=\"removeCopy\" hidden>Delete this copy\u003c/button>\n \u003c/form>\n \u003cdiv id=\"projectInfo\" role=\"status\">\u003c/div>\n\u003c/dialog>\n\u003cdialog id=\"rotation\">\u003c/dialog>\n\n\u003cscript id=\"projectSeed\" type=\"application/json\">@@SEED@@\u003c/script>\u003cscript id=\"dataset\" type=\"application/json\">@@ATLAS@@\u003c/script>\n\u003cscript>@@SOURCE@@\u003c/script>\u003c/body>\u003c/html>\n\n\u003c!-- Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow)\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n\nBodoni Moda — @fontsource-variable/bodoni-moda 5.3.1\n\nCopyright 2020 The Bodoni Moda Project Authors (https://github.com/indestructible-type/Bodoni) BodoniModa-Italic[opsz,wght].ttf: Copyright 2020 The Bodoni Moda Project Authors (https://github.com/indestructible-type/Bodoni)\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n\n\nNunito — @fontsource-variable/nunito 5.3.1\n\nCopyright 2014 The Nunito Project Authors (https://github.com/googlefonts/nunito) Nunito-Italic[wght].ttf: Copyright 2014 The Nunito Project Authors (https://github.com/googlefonts/nunito)\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n\n\nSource Serif 4 — @fontsource-variable/source-serif-4 5.3.2\n\nGoogle Inc.\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n\n\nAtkinson Hyperlegible — @fontsource/atkinson-hyperlegible 5.3.1\n\nCopyright 2020 Braille Institute of America, Inc. AtkinsonHyperlegible-Italic.ttf: Copyright 2020 Braille Institute of America, Inc. AtkinsonHyperlegible-Bold.ttf: Copyright 2020 Braille Institute of America, Inc. AtkinsonHyperlegible-BoldItalic.ttf: Copyright 2020 Braille Institute of America, Inc.\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n\n\nBarlow Condensed — @fontsource/barlow-condensed 5.3.1\n\nCopyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-ThinItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-ExtraLight.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-ExtraLightItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-Light.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-LightItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-Regular.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-Italic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-Medium.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-MediumItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-SemiBold.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-SemiBoldItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-Bold.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-BoldItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-ExtraBold.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-ExtraBoldItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-Black.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) BarlowCondensed-BlackItalic.ttf: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow)\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n\n\nIBM Plex Mono — @fontsource/ibm-plex-mono 5.3.2\n\nCopyright 2017 IBM Corp. All rights reserved. IBMPlexMono-ThinItalic.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-ExtraLight.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-ExtraLightItalic.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-Light.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-LightItalic.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-Regular.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-Italic.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-Medium.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-MediumItalic.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-SemiBold.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-SemiBoldItalic.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-Bold.ttf: Copyright 2017 IBM Corp. All rights reserved. IBMPlexMono-BoldItalic.ttf: Copyright 2017 IBM Corp. All rights reserved.\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n\"Font Software\" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n\"Reserved Font Name\" refers to any names specified as such after the\ncopyright statement(s).\n\n\"Original Version\" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n\"Modified Version\" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n\"Author\" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n -->";
$('dataset').remove();$('projectSeed').remove();
// Original Paperboard spot illustrations. All geometry is in a 360 × 200 coordinate system.
const SCENES=(()=>{
  const ink='#000', paper='#fff';
  const path=(d,f=ink)=>'<path fill="'+f+'" d="'+d+'"/>';
  const line=(d,w=4,c=ink,f='none')=>'<path fill="'+f+'" stroke="'+c+'" stroke-width="'+w+'" d="'+d+'"/>';
  const shape=(d,w=4)=>line(d,w,ink,paper);
  const rect=(x,y,w,h,r=0,f=ink,s=0)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+f+'"'+(s?' stroke="'+ink+'" stroke-width="'+s+'"':'')+'/>';
  const oval=(x,y,r,h=r,f=ink,s=0)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+r+'" ry="'+h+'" fill="'+f+'"'+(s?' stroke="'+ink+'" stroke-width="'+s+'"':'')+'/>';
  const disc=(x,y,r,f=ink,s=0)=>oval(x,y,r,r,f,s);
  const group=(x,y,k,draw)=>'<g transform="translate('+x+' '+y+') scale('+k+')">'+draw+'</g>';
  const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const pine=(x,y,h,c=ink)=>group(x,y,h/100,path('M-3 0V-11H-25L-10-40L-20-36L-8-63L-14-60L0-100L14-60L8-63L20-36L10-40L25-11H3V0Z',c));
  const stand=(a,c=ink)=>a.map(([x,y,h])=>pine(x,y,h,c)).join('');
  const birds=(x,y,k=1)=>group(x,y,k,line('M0 0Q11-2 17 7Q20-3 30-5M30 11Q38 9 44 16Q46 8 54 7',3.5));
  const wind=(x,y,k=1)=>group(x,y,k,path('M0 22L16 17Q23 0 39 8Q64-11 75 15L101 22ZM67 29H118V32H67Z'));
  const star=(x,y,r,c=paper)=>group(x,y,r/10,path('M0-11L2-2L10 0L2 2L0 11L-2 2L-10 0L-2-2Z',c));
  const darkSky=rect(9,8,342,183,7);
  const base=line('M22 172H338M54 182H103M260 182H307',4);
  const scenes=[];
  let groupName='Landscapes';
  function add(id,name,art){
    scenes.push({id,name,group:groupName,svg:'<g stroke="none" stroke-linejoin="round" stroke-linecap="round">'+rect(0,0,360,200,0,paper)+art+'</g>'});
  }
  add('fjord','Fjord at dawn',
    disc(227,40,28)+birds(82,20,.9)
    +shape('M32 124L112 59L126 66L159 33L188 62L195 60L232 99L258 75L312 124Z')
    +path('M159 37L139 63L163 54L175 63L167 63L196 98L178 87L161 72L138 82L146 68L112 91L132 85L104 123H247L195 60L202 81L174 51L181 65Z')
    +path('M11 37L41 52L77 99L95 101L146 133H11ZM349 26L316 46L301 71L275 84L254 111L217 129H349Z')
    +path('M14 52L41 71L45 89L54 88L73 111L51 100L54 110L33 92L28 71ZM348 42L324 61L307 89L293 96L270 119L300 104L290 116L321 93L321 80Z',paper)
    +line('M34 142H117M91 151H145M193 133H208M252 139H342M272 150H327M119 179H235M151 188H195M121 166H139M234 164H255',3)
    +path('M143 160H216L206 169H156ZM178 155H151L178 111ZM184 121L204 155H184Z')
    +stand([[31,178,76],[58,184,54],[80,188,44],[300,183,50],[330,186,75]])
    +path('M11 164Q75 165 109 190H11ZM349 166Q294 168 261 190H349Z'));
  add('aurora','Northern lights',
    darkSky+path('M9 60C92-44 85 97 158 53S269 9 351 33V42C277 28 240 29 158 87S93 1 9 84Z',paper)
    +line('M14 98C85 2 75 175 166 105S281 41 343 53',4,paper)
    +line('M38 36L30 77M47 33L40 73M56 37L49 69M65 38L58 70M74 43L66 73M83 50L75 79M92 58L85 86M101 64L94 94M110 67L103 101M119 71L111 109M128 71L120 113M137 68L129 112M146 68L139 107M155 64L148 101M164 60L157 97M173 55L166 89M182 50L175 82M191 45L184 76M200 39L193 69M209 35L202 64M218 33L211 59M227 31L220 55M236 29L229 50M245 27L238 47M254 24L247 44M263 23L256 43M272 23L265 42M281 23L274 41M290 23L283 41M299 23L292 41M308 25L301 41M317 26L310 43M326 28L319 43',3,paper)
    +star(24,23,7)+star(134,26,10)+star(238,88,9)+star(318,71,10)+star(61,93,7)
    +path('M9 136L55 111L75 134L87 129L109 149L148 119L161 124L202 84L246 126L268 108L277 112L303 92L351 127V170H9Z',paper)
    +path('M201 96L175 128L188 124L157 151L155 130L121 160H246L210 116L223 123ZM236 151L303 100L285 127L308 117L294 144Z')
    +path('M9 145Q72 158 122 166Q196 189 351 144V191H9Z')
    +stand([[29,165,72],[50,167,46],[70,167,57],[92,168,35],[115,173,30],[275,162,30],[292,164,49],[311,162,38],[331,158,77]])
    +line('M109 172H254M159 182H209M227 182H236',3,paper));
  add('lighthouse','Coastal beacon',
    disc(82,67,45)+path('M32 89H144V94H32ZM39 102H139V107H39Z',paper)+birds(273,34)+wind(36,121,.62)
    +line('M15 152H345M17 162H98M47 172H74M25 182H59M297 162H340M321 172H345',3)
    +shape('M173 159L187 63H214L229 159Z',5)
    +path('M184 82H218L221 102H181ZM177 125H224L227 145H174Z')
    +rect(197,109,7,10,3)+rect(181,38,39,26,0,paper,5)+rect(194,40,13,24,4)
    +path('M172 38L200 18L229 38ZM198 12H203V26H198Z')+disc(200.5,13,4)
    +line('M169 53V66H232V53M170 53H232M178 72H222M133 42L158 48M133 58L158 54M239 48L255 43M239 54L255 59',3)
    +shape('M225 131H283V157H225Z')+path('M217 131L238 106H275L293 131Z')+rect(239,138,12,20)+rect(261,138,12,11)
    +path('M78 188L104 169L144 166L167 150L237 155L267 148L299 174L313 188Z')
    +path('M123 174L157 169L168 157L196 159L169 167L153 179L164 171ZM254 161L266 155L294 179L268 168Z',paper));
  add('cliff','Cliff walk',
    disc(245,46,33)+birds(158,22,.78)+wind(15,14,.75)
    +shape('M15 146L77 87L133 146Z')
    +path('M154 148L215 99L228 105L258 83L270 94L291 72L301 77L349 49V148Z')
    +path('M349 65L313 95L313 87L283 117L310 106L292 132L328 113ZM258 89L225 119L243 114L239 123L271 101Z',paper)
    +line('M110 158H328M244 168H348M195 178H276M300 185H328M146 188H231',3.5)
    +path('M10 65L57 77L106 73L177 77L173 98L150 118L159 125L136 138L121 190H10Z')
    +path('M169 83L136 93L98 89L116 99L90 124L135 102L124 124L152 101ZM20 79L54 91L38 126L62 103L73 103L44 154L22 179L56 110L40 114ZM102 150L132 124L110 168L110 181L82 181Z',paper)
    +disc(144,40,5)+line('M144 49L141 61L135 75M141 61L148 65L150 75M141 49L154 56L157 51',5)+line('M158 48L166 77',2.5)+rect(132,46,8,14,3));

  groupName='Home';
  const pane=(x,y,w=34,h=30,c=ink)=>rect(x,y,w,h,0,c)
    +line('M'+(x+w/2)+' '+y+'v'+h+'M'+x+' '+(y+h*.43)+'h'+w,3,c===ink?paper:ink);
  add('cabin','Winter cabin',
    darkSky+disc(269,48,25,paper)+disc(280,39,24)
    +star(41,51,8)+star(101,24,8)+star(67,72,5)+star(187,38,6)+star(304,22,5)+star(224,47,7)
    +stand([[44,156,87],[67,153,58],[90,155,105],[118,150,58],[249,155,49],[275,156,80],[302,152,60],[325,163,103]],paper)
    +path('M9 153Q98 137 168 150T351 143V191H9Z',paper)
    +rect(99,103,149,51,0,paper,4)+rect(105,109,79,44)
    +pane(122,118,44,25,paper)+rect(204,117,24,36)+rect(211,123,10,11,0,paper)
    +rect(134,58,12,24,0,ink)+path('M133 56H147V81H133Z',paper)
    +path('M144 49C108 43 151 25 125 15C166 20 128 38 144 49Z',paper)
    +path('M87 108L128 64H218L263 108H253L216 73L182 108Z',paper)
    +path('M86 110H185L216 79L250 110H261L216 68H132L122 79H191L177 91H110L103 98H174L169 103H95Z')
    +stand([[30,178,79],[61,177,54],[290,174,45],[327,181,77]])
    +path('M11 165Q84 156 139 190H11ZM349 164Q305 164 249 190H349ZM210 157H223C186 169 282 168 215 190H171C261 170 162 170 210 157Z')
    +line('M106 164H149M136 171H162M242 163H266',3));
  add('house','Garden house',
    disc(291,40,28)+wind(14,35,.6)+birds(130,15,.68)
    +stand([[44,170,97],[65,170,58],[310,170,97],[327,171,59]])
    +rect(91,85,183,86,0,paper,5)+rect(95,80,92,13,0,paper)+rect(185,86,91,83)
    +rect(92,46,17,42)+path('M147 34H237L292 92H195Z')
    +shape('M74 95L140 33L205 95H192L140 47L87 95Z')
    +line('M169 44L203 81H267M182 57H248M195 70H261M194 44L229 81M218 44L253 81',2.8,paper)
    +line('M91 91V101',5)+disc(140,79,11)+line('M130 79H150M140 69V89',2.7,paper)
    +pane(106,107,32,37)+rect(148,107,26,62)+rect(155,115,12,17,0,paper)
    +pane(202,107,56,37,paper)+line('M201 151H260',4,paper)
    +path('M20 170Q22 147 39 157Q56 131 71 154Q94 141 95 170ZM260 171Q258 148 278 155Q285 136 305 154Q327 138 341 171Z')
    +line('M17 172H342M143 180H180M131 189H192M71 181H102M236 181H267',4));
  add('reading','Coffee and books',
    base+rect(60,25,113,117,2,paper,5)
    +disc(145,54,16)+path('M65 126L102 71L127 103L149 85L167 106V135H65Z')
    +line('M117 25V138M60 80H173',4)+line('M117 94V132',3,paper)
    +shape('M45 145H159Q145 158 159 171H45Q25 158 45 145Z',5)
    +path('M31 144H127Q113 159 127 172H31Q12 158 31 144Z')+line('M45 157H104',4,paper)
    +rect(51,123,120,21,4,paper,4)+rect(94,126,76,16,0,ink)+line('M138 134H159',4,paper)
    +path('M82 128H94V156L88 151L82 156Z',paper)
    +line('M230 119H247C275 118 263 157 237 153H225',8)
    +path('M164 111H243V134Q243 167 204 167Q164 167 164 134Z')
    +oval(203.5,111,39.5,10,paper,5)+oval(203.5,114,33,6)
    +line('M176 126Q176 147 188 151',4,paper)
    +line('M163 164H254',5)+path('M189 94C168 76 210 64 189 39C223 62 184 77 189 94ZM211 92C201 78 224 74 218 53C242 74 212 80 211 92Z')
    +path('M282 132Q262 96 250 95Q280 85 291 126Q294 81 272 58Q309 61 298 128Q307 75 337 81Q314 119 305 128Q330 96 344 111L307 136Z')
    +shape('M270 128H322L314 171H278Z')+rect(267,127,58,10,2)+line('M283 145L286 163',4));
  const leaf=(x,y,a,k=1)=>'<g transform="translate('+x+' '+y+') rotate('+a+') scale('+k+')">'+
    path('M0 0C-20-11-19-35 0-57C21-30 19-8 0 0Z')+
    line('M0 0V-34',3,paper)+'</g>';
  add('plants','Window garden',
    base+line('M160 119V51M161 106L196 76M161 92L129 66M155 123L127 108',4)
    +leaf(159,71,6,1.04)+leaf(182,90,36,.98)+leaf(148,81,-39,1.18)+leaf(132,111,-61,.87)+leaf(169,110,75,.8)
    +path('M108 115H211L199 170H120Z')+line('M117 125H200M124 135L129 160M137 135L141 160M150 135L151 160',3,paper)
    +path('M55 145V101Q65 82 74 101V129H81V117Q88 109 94 117V132Q94 141 73 141V151ZM55 133Q31 133 31 122V108Q39 100 45 109V120H55Z')
    +rect(37,144,55,27,6,paper,5)+rect(33,141,63,8,2)
    +shape('M245 122L234 77L223 81L244 148ZM282 119C342 70 354 151 297 156V144C336 136 326 98 282 135Z')
    +path('M239 111H301V162Q301 171 290 171H250Q239 171 239 162Z')
    +line('M251 119V160M268 119H289',4,paper)
    +path('M219 83L216 70L239 65L239 78Z')+disc(216,90,3)+disc(214,102,3)
    +star(66,49,10,ink)+star(279,61,12,ink)+star(304,37,7,ink));

  groupName='Workshop';
  const machine=(x,y,k,spools=true)=>group(x,y,k,
    (spools?rect(13,0,112,32,9)+repeat(4,i=>rect(21+i*25,6,20,19,6,paper)+rect(26+i*25,7,10,18,4)):'')
    +rect(0,35,138,136,5)+rect(9,56,120,105,2,paper)+rect(10,42,39,7,1,paper)
    +rect(98,39,30,13,2,paper)+disc(121,45.5,4)
    +line('M18 54V163M120 54V163M18 74H120',5)
    +rect(53,63,32,25,4)+disc(69,75,8,paper)+disc(69,75,4)
    +path('M62 87H76L71 94H67Z')
    +line('M13 146H126M30 145V165M108 145V165',6)
    +(spools?path('M44 145C25 126 61 116 53 99H85C77 116 113 126 94 145Z')
      +line('M47 137H73M49 128H72M56 119H74M62 110H72',3,paper):
      path('M34 145L29 128H44V111H53V101H75V111H90V127H108L97 145Z')
      +rect(52,117,13,10,1,paper)+rect(72,117,11,10,1,paper)+disc(93,134,4,paper)));
  add('printing','Two print stations',
    base+machine(31,9,.96)+machine(191,9,.96,false)
    +line('M236 44V26Q236 12 254 12H295Q310 12 310 28V44',4)
    +rect(247,14,53,24,4)+repeat(5,i=>rect(251+i*10,18,4,16,1,paper)));
  const spool=(x,y,r)=>group(x,y,r/50,
    disc(0,0,50)+disc(0,0,41,paper)+disc(0,0,30)+disc(0,0,13,paper)+disc(0,0,7)
    +repeat(6,i=>'<g transform="rotate('+i*60+')">'+rect(-5,28,10,15)+'</g>'));
  add('printer','Desktop printer',
    base+spool(271,61,46)+line('M271 61V167M250 167H295',8)
    +line('M270 15H202Q145 15 145 55V85',4)
    +path('M54 153H231L242 163V171H45V163Z')
    +rect(71,47,15,111,2)+rect(205,47,15,111,2)
    +rect(67,38,157,18,4)+rect(56,73,176,19,3)
    +line('M74 82H218M78 47H119',3,paper)
    +rect(124,62,42,37,5)+disc(145,81,12,paper)+disc(145,81,7)
    +path('M136 96H154L147 108H143ZM96 149H194L185 140H105Z')
    +path('M115 139V126H128V113H162V126H175V139Z')
    +line('M129 132H164M136 119H155M61 161H99',3,paper)
    +rect(187,157,34,10,2,paper)+disc(214,162,3)
    +star(33,67,10,ink)+star(55,40,7,ink)+star(317,129,10,ink));
  add('filament','Filament reels',
    base+line('M169 25C239 26 248 2 304 20Q318 25 323 42',4)
    +path('M180 24H111V163H179C224 163 239 32 180 24Z')+oval(180,93.5,54,70)
    +repeat(7,i=>line('M'+(125+i*10)+' 34c59 6 55 117 0 120',3,paper))
    +oval(110,94,62,71,paper,5)+group(110,94,1,'<g transform="scale(1 1.16)">'+spool(0,0,56)+'</g>')
    +path('M278 68H220V171H278C337 171 337 68 278 68Z')+repeat(6,i=>line('M'+(226+i*10)+' 75c43 0 43 88 0 88',3,paper))
    +oval(220,119.5,48,54,paper,5)+group(220,119.5,1,'<g transform="scale(1 1.12)">'+spool(0,0,43)+'</g>')
    +line('M281 166Q297 187 226 187H151Q133 187 133 179',4)
    +star(35,41,11,ink)+star(51,18,6,ink));
  add('bench','Workbench',
    base+rect(115,25,188,104,4,paper,5)
    +repeat(6,y=>repeat(12,x=>disc(124+x*15,36+y*16,1.7)))
    +rect(248,125,65,46,4)+rect(257,134,47,10,2,paper)+rect(257,151,47,10,2,paper)
    +rect(275,134,11,6,1)+rect(275,151,11,6,1)
    +shape('M56 165L28 101L75 47L83 55L41 103L68 165Z')
    +disc(34,102,12)+disc(34,102,4,paper)+disc(81,46,11)
    +path('M69 59L94 36L129 59L93 95Z')+line('M87 99L132 56M35 167H88',7)
    +line('M103 104L112 116M121 91L136 103M132 77L148 84',3)
    +shape('M145 35H194V53H177V106Q170 119 162 106V53H145Z')+rect(164,73,11,36,4)
    +path('M211 38V72Q195 78 209 107H224Q236 78 220 72V38Z')
    +shape('M249 43L249 61L256 66L264 61V43Q285 58 263 75V104Q257 116 249 104V75Q228 58 249 43Z')
    +rect(107,132,125,39,4)+rect(145,123,48,13,2,paper,5)
    +line('M112 148H227',3,paper)+rect(160,142,17,14,1,paper));

  groupName='Travel';
  const wheel=(x,y)=>disc(x,y,23)+disc(x,y,16,paper)+disc(x,y,7)+repeat(5,i=>'<g transform="translate('+x+' '+y+') rotate('+72*i+')">'+path('M-3 2L-6-18L2-15L3-3Z')+'</g>');
  const car=(x,y,k=1)=>group(x,y,k,
    shape('M11 84L22 48L11 39L59 19Q76 13 101 13H151Q181 13 232 53L289 66L310 85V108L300 117H21L6 104Z',5)
    +path('M39 49L84 24H151Q171 24 212 53L82 55Z')
    +path('M80 19L86 19L74 56H66ZM136 17H144L151 57H141ZM164 46L179 35L185 39L175 46Z',paper)
    +path('M5 94L32 97L60 106H272L311 94V112L303 118H17L5 108ZM16 57H49L62 70H11ZM289 69L303 82H277L256 71Z')
    +line('M101 66H117M154 66H170M141 62L137 99M96 100L208 92M207 66L212 82',3)
    +rect(196,48,26,12,4)+disc(67,111,29,paper,3)+disc(248,111,29,paper,3)+wheel(67,111)+wheel(248,111));
  add('electric','Electric crossover',
    disc(248,48,35)+birds(49,24)+wind(107,14,.68)
    +stand([[301,140,49],[319,140,85],[335,140,46]])
    +path('M258 139Q289 125 347 134V143H258Z')+line('M258 102L280 108L298 124V148',15,paper)+car(18,47,.90)+line('M19 174H341M72 184H123M248 184H280',4));
  add('charging','Charging stop',
    wind(21,28,.91)+birds(187,31,.7)+stand([[145,101,60],[169,109,81],[187,106,38]])
    +rect(247,19,68,150,8)+rect(255,28,52,50,4,paper)
    +path('M286 33L266 55H278L275 73L297 48H283Z')
    +line('M245 168H320',8)+line('M310 55Q333 55 333 82V132Q333 147 317 146M250 105C221 92 255 42 223 61C196 75 243 138 204 138',6)
    +rect(266,90,31,7,3,paper)+rect(266,106,17,7,3,paper)
    +car(13,76,.66)+line('M21 171H341M52 182H104M203 182H261',4)
    +rect(206,132,12,13,2));
  add('ferry','Ferry crossing',
    disc(75,52,33)+birds(261,25,1.1)
    +path('M13 56L63 97L79 89L125 136H13ZM347 54L294 103L281 96L243 137H347Z')
    +path('M13 68L36 89L30 86L57 122L26 100ZM347 66L323 94L332 89L303 123L343 99Z',paper)
    +line('M152 86V26M139 46H166M131 64H174M153 45L111 94M153 45L196 94',3)
    +path('M152 26L183 33L152 40Z')+rect(185,60,17,35,1)+rect(185,67,17,7,0,paper)
    +shape('M65 134V105H89L110 82H235L263 107H285V134Z',5)
    +rect(104,79,138,6)+rect(77,103,199,6)
    +repeat(7,i=>rect(115+i*17,89,12,10,1))+repeat(11,i=>rect(80+i*18,114,13,11,1))
    +path('M36 130H245L323 117L295 154H61Z')
    +line('M68 140H217',3,paper)+disc(286,137,5,paper)
    +line('M17 146H46M314 146H342M25 156H333M58 166H123M147 166H288M111 176H253M161 186H212M307 166H338',3));
  add('road','Mountain road',
    disc(205,47,34)+birds(84,25,.9)
    +shape('M17 126L88 72L105 79L140 44L197 105L245 64L259 70L288 44L346 117L342 130H17Z')
    +path('M141 47L119 81L139 70L128 93L155 76L177 116L206 114ZM88 75L64 109L102 87L100 98L113 85ZM288 47L265 82L274 77L267 96L293 68L298 86L304 81L331 120H345Z')
    +path('M12 103Q116 93 185 123Q250 100 348 108V190H12Z')
    +path('M96 190C98 159 238 151 221 139S119 130 154 117L167 118C146 125 216 125 239 135C273 150 166 161 198 190Z',paper)
    +path('M135 190L144 190L149 181H142ZM158 173L165 173L180 166H173ZM198 159L205 159L219 153H214ZM229 147L233 147L237 142H233Z')
    +stand([[36,143,92],[57,133,65],[88,152,50],[314,148,88],[334,128,50],[279,152,57]])
    +line('M22 121L63 129M55 139L99 138M24 166L74 161M253 177L324 161M289 182L329 175M267 141L310 136',3,paper));
  groupName='Gaming';
  const squares=(rows,x,y,k,color=ink)=>rows.map((row,i)=>[...row].map((ch,j)=>ch==='1'?rect(x+j*k,y+i*k,k,k,0,color):'').join('')).join('');
  const keep=(x,h)=>group(x,170-h,1,()=>path('M0 0H12V12H24V0H36V12H48V0H60V'+h+'H0Z')+rect(24,32,12,22,0,paper)+rect(13,75,8,9,0,paper)+rect(40,75,8,9,0,paper));
  add('pixel-tower','Castle checkpoint',rect(27,171,307,10)+rect(54,181,256,7)+keep(57,124)+keep(243,124)+keep(150,142)
   +path('M100 100H260V171H100Z')+path('M149 171V138H160V125H200V138H211V171Z',paper)+line('M180 30V6H220L208 16L220 26H180',4,ink,ink)
   +squares(['0110110','1111111','1111111','0111110','0011100','0001000'],164,71,5,paper)+line('M76 123H102M247 134H270M226 158H254M102 147H125M93 151V160M256 107V116',4,paper));
  add('night-run','Night runner',rect(10,10,340,180,3)+disc(288,53,24,paper)+disc(298,46,22)+star(40,37,8)+star(117,53,6)+star(239,76,9)+star(192,31,6)+star(321,104,5)
   +path('M10 154H66V131H111V157H187V148H221V105H261V147H278V123H345V181H10Z',paper)
   +path('M10 163H80V143H100V167H203V156H231V112H250V157H284V132H340V180H10Z')
   +squares(['00100000100','00111111100','01111111110','11100100111','11111111111','00111111100','01110101110','11000100011'],103,65,9,paper)
   +Array.from({length:16},(_,i)=>rect(24+i*20,168,13,6,0,paper)).join(''));
  groupName='Development';
  add('dev-monitor','Developer terminal',rect(56,13,244,143,10)+rect(66,24,224,112,5,paper)+rect(66,25,224,18,2)+disc(77,33,4,paper)+disc(90,33,4,paper)+disc(103,33,4,paper)
   +line('M144 62L115 87L144 110M212 62L241 87L212 110M189 53L168 121',9)
   +path('M154 150H202L207 174H230V182H126V174H149Z')+line('M22 184H340',4)+rect(307,143,28,37,6)+line('M335 146Q357 146 340 166H335M313 132L318 124L314 115M326 132L330 123L326 115',4));
  add('git-graph','Feature branch',line('M24 66H336M77 66Q110 66 118 112Q123 139 158 139H208Q245 139 255 104Q267 66 298 66',8)
   +[39,94,177,274,321].map(x=>disc(x,66,17)+disc(x,66,9,paper)).join('')+disc(152,139,20)+disc(218,139,20)
   +line('M141 139L149 147L162 132M207 139L215 147L228 132',4,paper)+line('M22 27H87M31 36H59M261 166H329M288 175H311',3));
  groupName='Household';
  add('armchair','Reading corner',line('M27 182H341M76 78V180M52 178H100M97 76V106',5)+path('M31 77L53 24H99L123 77Z')+rect(136,42,140,120,29)
   +rect(148,53,116,77,18,paper)+rect(111,98,39,70,14)+rect(262,98,39,70,14)+rect(151,123,110,28,8,paper)
   +path('M127 160H145V183H127ZM267 160H285V183H267ZM155 76L183 64L197 107L167 118Z')+line('M308 166L325 139M317 159L312 125M321 152L341 134',4)+rect(306,165,26,15));
  add('greenhouse','Greenhouse',line('M23 180H337M58 176V78L180 12L302 78V176M35 88L180 10L325 88M58 78H302M96 78L180 13L264 78M180 13V178M103 78V178M257 78V178',5)
   +[79,142,216,281].map((x,i)=>group(x,178,i%2?.94:.8,()=>path('M-17 -28H17L12 0H-12ZM0 -50Q-27 -50 -25 -78Q-1 -74 0 -50M0 -36Q1 -61 24 -63Q27 -42 0 -36')+line('M0 -27V-70',4))).join(''));

  return scenes;
})();

// The display also accepts these 24 × 24 paths. Keep commands to M, L and Z.
const EXTRA_ICONS = {
  sofa: 'M5 10L5 6L7 4L17 4L19 6L19 10M3 10L6 10L7 12L7 14L17 14L17 12L18 10L21 10L22 12L21 19L3 19L2 12ZM5 19L5 21M19 19L19 21M12 5L12 11',
  kitchen: 'M4 4L20 4L20 21L4 21ZM4 9L20 9M8 13L16 13L16 17L8 17ZM7 2L10 2M14 2L17 2M7 6.5L8 6.5M12 6.5L13 6.5',
  garage: 'M2 21L2 8L12 3L22 8L22 21M6 21L6 10L18 10L18 21M6 14L18 14M6 18L18 18',
  door: 'M3 21L21 21M6 21L6 3L18 3L18 21M14 13L15 13',
  lamp: 'M4 14L8 3L16 3L20 14ZM12 14L12 21M8 21L16 21M17 14L17 18',
  bath: 'M2 12L22 12M3 12L4 17L7 19L17 19L20 17L21 12M7 19L6 21M17 19L18 21M5 12L5 5L7 3L9 3L11 5M9 7L13 3',

  sunrise: 'M2 17L22 17M6 21L18 21M7 17L8 14L10 12.5L12 12L14 12.5L16 14L17 17M12 8L12 2M9 5L12 2L15 5M3 9L5 11M19 11L21 9',
  sunset: 'M2 17L22 17M6 21L18 21M7 17L8 14L10 12.5L12 12L14 12.5L16 14L17 17M12 2L12 8M9 5L12 8L15 5M3 9L5 11M19 11L21 9',
  storm: 'M6 15L4 15L2 12L3 9L6 8L8 4L12 3L16 5L17 8L20 9L22 12L20 15L18 15M13 10L8 17L13 17L11 22L17 14L12 14Z',
  mist: 'M3 12L7 12M11 12L21 12M5 8L7 6L10 6L12 3L16 3L19 7M2 16L14 16M18 16L22 16M5 20L19 20',
  waves: 'M2 7L5 5L8.5 7L12 5L15.5 7L19 5L22 7M2 13L5 11L8.5 13L12 11L15.5 13L19 11L22 13M2 19L5 17L8.5 19L12 17L15.5 19L19 17L22 19',

  solar: 'M2 17L5 5L19 5L22 17ZM4 11L20 11M10 5L9 17M14 5L15 17M12 17L12 21M8 21L16 21',
  turbine: 'M12 8L14 9L14 11L12 12L10 11L10 9ZM12 8L11 2L13 2L14 5L13 8M14 10L21 12L20 14L17 14L14 12M10 10L4 15L3 13L5 10ZM11 12L10 22M13 12L14 22M7 22L17 22',
  meter: 'M4 2L20 2L20 22L4 22ZM8 6L16 6L16 10L8 10ZM8 18L10 15L13 14L16 17M12 18L15 14',
  socket: 'M3 3L21 3L21 21L3 21ZM6 10L8 7L12 6L16 7L18 10L18 14L16 17L12 18L8 17L6 14ZM10 11L10 13M14 11L14 13',
  heating: 'M3 11L21 11L21 19L3 19ZM8 11L8 19M12 11L12 19M16 11L16 19M6 19L6 21M18 19L18 21M7 7L6 5L7 2M13 7L12 5L13 2M19 7L18 5L19 2',

  road: 'M2 21L8 3M22 21L16 3M12 3L12 5M12 9L12 12M12 16L12 21',
  pin: 'M12 22L6 15L4 11L4 8L6 4L10 2L14 2L18 4L20 8L20 11L18 15ZM9 9L10 7L12 6L14 7L15 9L14 11L12 12L10 11Z',
  charger: 'M2 21L16 21M4 21L4 4L6 2L12 2L14 4L14 21M10 6L7 11L11 11L8 16M14 12L17 12L17 17L19 19L21 17L21 8L18 5M18 9L21 9',
  compass: 'M2 12L3 8L5 5L8 3L12 2L16 3L19 5L21 8L22 12L21 16L19 19L16 21L12 22L8 21L5 19L3 16ZM7 17L10 10L17 7L14 14ZM10 10L14 14',
  route: 'M9 6L7 9L4 9L2 6L4 3L7 3ZM15 18L17 15L20 15L22 18L20 21L17 21ZM9 6L18 6L20 8L20 10L18 12L6 12L4 14L4 16L6 18L15 18',
  key: 'M10 16L5 21L2 21L2 17L10 9L10 6L13 3L17 2L21 5L22 9L20 13L17 14L14 14L12 16ZM16 7L17 8M6 14L8 16',

  spool: 'M2 11L3 7L6 4L10 3L14 4L17 7L18 11L17 15L14 18L10 19L6 18L3 15ZM7 11L8 9L10 8L12 9L13 11L12 13L10 14L8 13ZM18 11L18 18L20 21L22 21',
  nozzle: 'M8 2L16 2L16 8L8 8ZM5 8L19 8L19 13L5 13ZM7 13L11 18L13 18L17 13M12 18L12 22M8 5L16 5',
  heatbed: 'M2 14L22 14L19 19L5 19ZM6 19L6 21M18 19L18 21M6 10L5 8L7 5L6 2M12 10L11 8L13 5L12 2M18 10L17 8L19 5L18 2',
  ruler: 'M2 16L16 2L22 8L8 22ZM6 12L9 15M9 9L11 11M12 6L15 9',
  bench: 'M2 9L22 9L22 13L2 13ZM5 13L5 21M19 13L19 21M5 18L19 18M6 9L6 4L11 4L11 9M16 9L16 2M14 2L18 2',

  router: 'M2 13L22 13L22 20L2 20ZM5 13L5 4M19 13L19 4M6 16.5L7 16.5M11 16.5L12 16.5M9 7L12 5L15 7M12 9L12 9.5',
  network: 'M9 2L15 2L15 8L9 8ZM2 16L8 16L8 22L2 22ZM16 16L22 16L22 22L16 22ZM5 16L5 12L19 12L19 16M12 12L12 8',
  memory: 'M2 5L22 5L22 17L2 17ZM2 14L22 14M6 9L6 11M10 9L10 11M14 9L14 11M18 9L18 11M5 17L5 20M10 17L10 20M14 17L14 20M19 17L19 20',
  repository: 'M5 19L5 5L7 3L19 3L19 21L7 21L5 19L7 17L19 17M10 3L10 12L13 10L16 12L16 3',
  latency: 'M3 4L3 20L22 20M6 14L10 10L14 13L21 5M16 5L21 5L21 10',

  alarm: 'M4 13L5 9L8 6L12 5L16 6L19 9L20 13L19 17L16 20L12 21L8 20L5 17ZM12 9L12 13L15 15M2 6L6 2M18 2L22 6M5 21L7 19M19 21L17 19',
  hourglass: 'M5 2L19 2M5 22L19 22M7 2L7 7L17 17L17 22M17 2L17 7L7 17L7 22M10 6L14 6M10 19L12 17L14 19',
  note: 'M4 3L20 3L20 15L14 21L4 21ZM14 21L14 15L20 15M8 8L16 8M8 12L13 12',
  flag: 'M5 22L5 3L10 2L15 4L21 3L21 13L15 14L10 12L5 13',

  info: 'M2 12L3 8L5 5L8 3L12 2L16 3L19 5L21 8L22 12L21 16L19 19L16 21L12 22L8 21L5 19L3 16ZM12 7L12 7.5M10 11L12 11L12 17M10 17L14 17',
  shield: 'M4 5L12 2L20 5L20 12L18 17L12 22L6 17L4 12ZM8 12L11 15L16 9',
  signal: 'M3 20L3 17M9 20L9 12M15 20L15 8M21 20L21 3',
  offline: 'M3 3L21 21M2 8L5 6M10 5L14 5L18 6L22 8M5 12L8 10M15 10L19 12M8 16L11 14L13 14M11 20L12 19L13 20L12 21Z'
};

const ICON_GROUPS = {
  Home: ['home','sofa','bed','kitchen','coffee','bath','door','garage','lamp','light','lock','camera','music','heart'],
  Weather: ['sun','moon','sunrise','sunset','cloud','rain','storm','snow','mist','wind','thermometer','droplet','leaf','mountain','waves'],
  Power: ['bolt','plug','battery','meter','chart','gauge','socket','heating','fan','solar','turbine'],
  Travel: ['car','charger','road','route','pin','compass','key','plane','globe'],
  Workshop: ['printer','nozzle','heatbed','spool','layers','cube','bench','ruler','wrench'],
  Systems: ['server','network','router','wifi','latency','monitor','cpu','memory','database','terminal','branch','repository','code'],
  Planning: ['clock','timer','alarm','hourglass','calendar','list','note','flag','tag','star'],
  Status: ['check','alert','bell','info','shield','signal','offline','activity','eye']
};

const NAMES = {
  Home: ['At home','Living room','Bedroom','Kitchen','Front door','Garage','Inside','Room temperatures','Air quality','Humidity'],
  Weather: ['Outdoors','Outside now','Local weather','Next few hours','Rain ahead','Wind speed','Feels like','Sunrise','Sunset','After dark'],
  Power: ['Grid import','Power now','Today’s energy','Electricity price','Next 12 hours','Price per kWh','Home power','Daily usage','Meter reading','Cost today'],
  Travel: ['Enyaq','Battery level','Driving range','Charge left','On the road','Cable status','Charging power','Before leaving','Next drive','Departure'],
  Workshop: ['Print bench','Printer 1','Printer 2','Bambu 1','Bambu 2','Print progress','Current layer','Bed temperature','Time remaining','Workshop'],
  Systems: ['Home lab','Node usage','Memory','CPU load','Home Assistant','Response time','Router','Service status','GitHub','Codex usage'],
  Planning: ['Local time','Today','This morning','This evening','Next event','Up next','On the calendar','Later today','Tomorrow','This week'],
  Status: ['Overview','Last update','Connected','On standby','In progress','Completed','Ready','Offline','Needs attention','Notifications']
};

// Each preset styles a single existing widget. The target provides its size.
const EXAMPLES = [
  {id:'living',name:'Living room temperature',group:'Home',kind:'room',title:'Living room',icon:'sofa'},
  {id:'house',name:'House cutaway',group:'Home',kind:'house',title:'Inside the house',icon:'home'},
  {id:'rooms',name:'Two room comparison',group:'Home',kind:'rooms',title:'Room temperatures',icon:'thermometer'},
  {id:'air',name:'Indoor air quality',group:'Home',kind:'air',title:'Indoor air',icon:'leaf'},

  {id:'outside',name:'Current conditions',group:'Weather',kind:'weather',title:'Outside now',icon:'cloud'},
  {id:'hourly',name:'Hourly outlook',group:'Weather',kind:'forecast',title:'Next few hours',icon:'rain'},

  {id:'grid',name:'Instant power draw',group:'Power',kind:'grid',title:'Power now',icon:'meter'},
  {id:'energy',name:'Power and daily usage',group:'Power',kind:'energy',title:'Grid import',icon:'plug'},
  {id:'price',name:'Electricity price curve',group:'Power',kind:'prices',title:'Price per kWh',icon:'chart'},

  {id:'car',name:'Enyaq and cable',group:'Travel',kind:'car',title:'Enyaq',icon:'charger'},
  {id:'charge',name:'Battery and range',group:'Travel',kind:'battery',title:'Enyaq battery',icon:'battery'},
  {id:'range',name:'Distance left',group:'Travel',kind:'range',title:'Driving range',icon:'road'},
  {id:'leaving',name:'Departure weather',group:'Travel',kind:'departure',title:'Before leaving',icon:'route'},

  {id:'bench',name:'Both printers',group:'Workshop',kind:'print-status',title:'Print bench',icon:'bench'},
  {id:'first',name:'First printer job',group:'Workshop',kind:'printer1',title:'Bambu 1',icon:'nozzle'},
  {id:'second',name:'Second printer job',group:'Workshop',kind:'printer2',title:'Bambu 2',icon:'spool'},
  {id:'sensor',name:'Workshop temperature',group:'Workshop',kind:'sensor',title:'Workshop',icon:'wrench'},

  {id:'nodes',name:'Server CPU and memory',group:'Systems',kind:'lab',title:'Node usage',icon:'cpu'},
  {id:'latency',name:'Service response times',group:'Systems',kind:'services',title:'Response time',icon:'network'},
  {id:'repo',name:'GitHub repository',group:'Systems',kind:'github',title:'Repository',icon:'repository'},
  {id:'usage',name:'Codex limits',group:'Systems',kind:'codex',title:'Codex usage',icon:'terminal'},

  {id:'time',name:'Digital time',group:'Planning',kind:'digital',title:'Local time',icon:'clock'},
  {id:'next',name:'Next calendar event',group:'Planning',kind:'next-event',title:'Up next',icon:'flag'},
  {id:'agenda',name:'Remaining events',group:'Planning',kind:'agenda',title:'Later today',icon:'calendar'}
];

const symbolsByGroup={
 'Gaming':{
 'pixel-heart':'M2 6L5 6L5 4L10 4L10 6L14 6L14 4L19 4L19 6L22 6L22 12L19 12L19 15L16 15L16 18L14 18L14 20L10 20L10 18L8 18L8 15L5 15L5 12L2 12Z M6 9L8 9',
 'control-pad':'M2 17L4 7L7 5L17 5L20 7L22 17L20 19L17 18L15 15L9 15L7 18L4 19ZM6 10L10 10M8 8L8 12M15 11L15.5 11M17.5 9L18 9',
 'power-up':'M4 10L8 6L8 3L16 3L16 6L20 10L20 14L16 14L16 20L8 20L8 14L4 14ZM4 12L20 12M10 16L10 17M14 16L14 17M10 8L14 8',
 'checkpoint':'M5 22L5 2L20 2L20 13L5 13M5 7.5L20 7.5M10 2L10 13M15 2L15 13M2 22L9 22',
 'extra-life':'M4 4L8 4L8 7L16 7L16 4L20 4M5 7L19 7L19 10L22 10L22 17L19 17L19 14L5 14L5 17L2 17L2 10L5 10ZM8 10L8 11M16 10L16 11M9 17L15 17M7 20L10 20M14 20L17 20'
 },
 'Development':{
 'pull-request':'M4 3L8 3L8 7L4 7ZM4 17L8 17L8 21L4 21ZM6 7L6 17M16 17L20 17L20 21L16 21ZM18 17L18 9L16 7L12 7M15 4L12 7L15 10',
 'merge':'M4 3L8 3L8 7L4 7ZM4 17L8 17L8 21L4 21ZM6 7L6 17M16 12L20 12L20 16L16 16ZM6 8L12 14L16 14',
 'commit':'M2 12L7 12M17 12L22 12M7 12L8 9L12 7L16 9L17 12L16 15L12 17L8 15Z',
 'test-run':'M3 3L21 3L21 21L3 21ZM3 8L21 8M7 13L11 17L17 11',
 'bug':'M8 7L9 4L15 4L16 7M7 8L17 8L17 17L14 20L10 20L7 17ZM7 10L3 6M17 10L21 6M7 14L2 14M17 14L22 14M7 17L3 21M17 17L21 21M12 13L12 20'
 },
 'Household':{
 'air-flow':'M2 8L12 8L14 6L13 4L11 4M4 12L20 12L22 10L21 8L19 8M2 16L15 16L17 18L16 20L14 20',
 'sprout':'M12 22L12 13L15 6L21 3L20 10L16 13L12 13M12 16L6 15L3 11L2 6L8 8L11 11ZM5 21L19 21',
 'fridge':'M6 2L18 2L18 21L6 21ZM6 9L18 9M9 5L9 6M9 12L9 15',
 'washer':'M4 2L20 2L20 22L4 22ZM4 7L20 7M7 4.5L8 4.5M15 4.5L17 4.5M7 14L8 11L12 9L16 11L17 14L16 17L12 19L8 17ZM7 14L10 13L14 15L17 14',
 'motion':'M8 4L10 2L12 4L10 6ZM4 12L6 8L12 8L14 11L17 11M10 8L9 14L14 16L15 21M9 14L6 19L2 20M17 3L20 5L22 9M17 7L18 8'
 }
};
for(const [group,paths] of Object.entries(symbolsByGroup)){
 Object.assign(D.icons,paths);ICON_GROUPS[group]=Object.keys(paths)
}
Object.assign(NAMES,{
 Gaming:['Print arcade','Pixel village','Checkpoint','Workshop clock','Power score','Charge hearts','Next level','High score'],
 Development:['Commit history','Open work','Reviews due','Pull requests','Build status','Build time','Weekly limit','Commit streak'],
 Household:['Lights on','Movement','Front door sensor','Fridge target','Freezer target','Laundry','Plug power','Hour forecast']
});
function featuredExamples(){
 const scenes=[
 ['Gaming','Print race','arcade-run'],['Gaming','Pixel village','pixel-village'],['Gaming','Charge hearts','game-car'],['Gaming','Pixel power','game-power'],
 ['Development','13 weeks of commits','github'],['Development','Build and review queue','dev-queue'],['Development','Trailing week','pipeline'],['Development','Codex limits','codex'],
 ['Interiors','Living room','lounge'],['Interiors','Bedroom','sleep'],['Interiors','Workshop','studio-room'],['Interiors','Air & outdoors','climate-air'],
 ['Botanical','Air and humidity','leaf-air'],['Botanical','Grid and daily use','leaf-grid'],['Botanical','Temperature canopy','grove'],['Botanical','Day or night','leaf-time'],
 ['Household','Hourly energy target','hour-target'],['Household','Smart plug meters','plug-bank'],['Household','Network availability','net-summary'],['Household','Lighting & movement','lights']
 ].map(([group,label,kind])=>({key:'spot-'+kind,label,group,tile:{kind}}));
 for(const [asset,label,kind,keys] of [
 ['pixel-tower','Castle checkpoint','game-car','charge range'],['night-run','Night shift','arcade-run','p1pct p2pct'],
 ['dev-monitor','Development desk','dev-queue','prs reviews issues build'],['git-graph','Commit branches','github','commits commitWeek streak'],
 ['armchair','Room and air','lounge','living indoorRH co2'],['greenhouse','Greenhouse','leaf-air','outside rain sunrise sunset']
 ])scenes.push({key:'spot-'+asset,group:'Pictures & readings',label,tile:{kind,readout:{...readPack(keys.split(' ')),picture:asset,share:36}}});
 return scenes
}

Object.assign(D.icons,EXTRA_ICONS);
// The palette, classic SVG fallbacks and live canvas marks share stable asset IDs.
// The dynamic IDs also survive the same saved-project validation as classic icons.
const iconFamilyMap={
 temperature:['Temperature','thermometer'],
 sun:['Sun','sun'],
 moon:['Moon','moon'],
 sunrise:['Sunrise','sunrise'],
 sunset:['Sunset','sunset'],
 power:['Grid load','bolt'],
 battery:['Battery level','battery'],
 car:['Car charge','car'],
 printer:['Print progress','printer'],
 filament:['Filament','spool'],
 humidity:['Humidity','droplet'],
 wind:['Wind','wind'],
 rain:['Weather now','rain'],
 air:['Air quality','leaf'],
 clock:['Clock hands','clock'],
 calendar:['Day of month','calendar'],
 cost:['Cost','tag'],
 chip:['CPU load','cpu'],
 link:['Connection','network']
};
const dynamicIconCatalog=Object.entries(iconFamilyMap).map(([name,[label]])=>({id:'ink-'+name,label,group:'Responsive'}));
const illustratedAliases={
 ...Object.fromEntries(Object.entries(iconFamilyMap).map(([name,[,classic]])=>[classic,name])),
 heating:'temperature',meter:'power',gauge:'power',cloud:'rain',memory:'chip',latency:'link'
};
function registerDynamicIcons(){
 const responsive=ICON_GROUPS.Responsive??=[];
 for(const {id} of dynamicIconCatalog){
  const classic=iconFamilyMap[id.slice(4)][1];
  D.icons[id]??=D.icons[classic];
  if(!responsive.includes(id))responsive.push(id)
 }
}

// Readings on a tile provide their own values, including zero. Standalone icons
// use the corresponding household reading instead of a permanently filled gauge.
function markReading(name,reading,d,dt){
 const min=dt.getHours()*60+dt.getMinutes();
 const rise=d.sunrise??480,set=d.sunset??1080;
 const daytime=rise<set?min>=rise&&min<set:min>=rise||min<set;
 const daylight=daytime?'sun':'moon';
 if(name==='sky'||name==='daylight')name=daylight;
 if(name==='weather'||name==='rain'&&reading?.icon!=='rain'){
  name=(d.rain??81)>=30?'rain':daylight
 }
 const matches=reading?.icon===name||
   (['battery','car'].includes(name)&&['battery','car'].includes(reading?.icon))||
   (['printer','filament'].includes(name)&&['printer','filament'].includes(reading?.icon));
 const defaults={temperature:d.living,power:d.power,battery:d.charge,car:d.charge,
  printer:d.print1,filament:d.print1,humidity:d.humidity,wind:d.wind,rain:d.rain,
  air:d.co2,clock:min,calendar:dt.getDate(),chip:d.cpu1??17};
 const value=matches&&Number.isFinite(reading.v)?reading.v:defaults[name]??0;
 return {name,value}
}

// Swap ink and paper when drawing a reversed heading. Redirecting just these two
// paint properties leaves the canvas around the glyph untouched, including on
// browsers without canvas filters.
function reversedMarkContext(ctx,ink){
 return new Proxy(ctx,{
  get(c,k){const a=c[k];return typeof a==='function'?a.bind(c):a},
  set(c,k,v){
   c[k]=(k==='fillStyle'||k==='strokeStyle')?(v==='#fff'?'#000':ink):v;
   return true
  }
 })
}
// At 16–32 px font hinting can close the holes in small white numerals.
// Use the same calendar silhouette with a pixel-aligned 3×5 day at this size.
function tinyDateMark(ctx,x,y,size,day,ink,white){
 const digits=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717'];
 const span=Math.floor(size),top=Math.floor(span/3),edge=Math.max(1,Math.floor(span/15));
 const text=String(day),step=Math.floor((span-top-edge*2-2)/5);
 ctx.translate(Math.round(x),Math.round(y-size/2));
 ctx.fillStyle=ink;
 ctx.fillRect(edge,edge*2,span-edge*2,span-edge*3);
 for(const xx of [.28,.72])ctx.fillRect(Math.round(span*xx-edge/2),0,edge,edge*3);
 ctx.fillStyle=white?'black':'white';
 ctx.fillRect(edge*2,top,span-edge*4,span-top-edge*2);
 ctx.fillStyle=ink;
 const left=Math.round((span-(text.length*4-1)*step)/2),start=top+Math.round((span-top-edge*2-step*5)/2);
 for(let i=0;i<text.length;i++)for(let row=0;row<5;row++)for(let col=0;col<3;col++){
  if(digits[text[i]][row]&(4>>col))ctx.fillRect(left+(i*4+col)*step,start+row*step,step,step)
 }
}
function unifiedMark(ctx,classic,x,y,size,ink='black',{family='auto',reading=null,d=state.readings,dt=new Date()}={}){
 if(!(size>0)||family==='none'||classic==='none')return false;
 const chosen=classic&&classic!=='auto'?classic:null;
 const source=chosen||reading?.icon;
 if(!source||source==='none')return false;
 const explicit=source.startsWith('ink-');
 const base=explicit?source.slice(4):source;
 const smart=Object.hasOwn(iconFamilyMap,base)?base:illustratedAliases[base]||base;
 const {name,value}=markReading(smart,reading,d,dt);
 const illustrated=family==='illustrated'||family==='auto'&&(!chosen||explicit);
 ctx.save();
 try{
  ctx.setLineDash([]);
  if(illustrated&&Object.hasOwn(iconFamilyMap,name)){
   const white=/^(?:white|#fff(?:fff)?|rgb\(255,\s*255,\s*255\))$/i.test(ink);
   if(name==='calendar'&&size>=16&&size<36&&Number.isInteger(value)&&value>=1&&value<=31)
    tinyDateMark(ctx,x,y,size,value,ink,white);
   else drawReadingIcon(white?reversedMarkContext(ctx,ink):ctx,name,x,y-size/2,size,value);
   return true
  }
  const path=chosen&&!explicit&&Object.hasOwn(D.icons,chosen)?chosen:
   Object.hasOwn(iconFamilyMap,name)?iconFamilyMap[name][1]:base;
  if(!Object.hasOwn(D.icons,path))return false;
  paintIcon(ctx,path,x,y,size,ink);
  return true
 }finally{ctx.restore()}
}

registerDynamicIcons();
const widgetKeys=Object.keys(D.widgets);
Object.assign(D.widgets,{
 picture:{label:'Picture',icon:'camera',w:8,h:4},
 symbol:{label:'Icon tile',icon:'star',w:4,h:4},
 nameplate:{label:'Name tile',icon:'none',w:6,h:2}
});
const paths={...D.icons,
 copy:'M8 8H20V21H8ZM4 16H3V3H15V4',
 book:'M12 6 Q8 3 2 5 V20 Q8 18 12 21 Q16 18 22 20 V5 Q16 3 12 6 V21',
 navGrid:'M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z',
 navFind:'M18 10 A7.5 7.5 0 1 1 3 10 A7.5 7.5 0 1 1 18 10 M16 16L22 22',
 navPanel:'M3 4H21V20H3ZM10 4V20',
 navDots:'M5 12h.1M12 12h.1M19 12h.1',
 styles:'M4 4H18V10H4Q2 10 2 8V6Q2 4 4 4ZM18 7H21V13H11V16M9 16H13V22H9Z',
 sliders:'M3 6H8M13 6H21M3 18H11M16 18H21M8 4H13V8H8ZM11 16H16V20H11Z',
 compare:'M12 2V22M8 4H3V20H8M16 4H21V20H16M16 8L20 4M16 14L21 9M16 20L21 15',
 image:'M3 4H21V20H3ZM3 15L9 9L15 15L18 12L21 15M16 8H16.1',
 type:'M4 8V4H20V8M12 4V20M8 20H16',
 grip:'M9 6H9.1M9 12H9.1M9 18H9.1M15 6H15.1M15 12H15.1M15 18H15.1',
 upload:'M12 4V16M6 10L12 4L18 10M4 16V21H20V16',
 folderAdd:'M2 6Q2 4 4 4H9L12 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18ZM12 10V17M8.5 13.5H15.5',

 download:'M12 3V16M7 11L12 16L17 11M4 15V21H20V15',
 repeat:'M4 10V8Q4 5 7 5H20L16 1M20 5L16 9M20 14V16Q20 19 17 19H4L8 15M4 19L8 23',
 expand:'M9 3H3V9M15 3H21V9M3 15V21H9M21 15V21H15',
 shrink:'M3 9H9V3M15 3V9H21M3 15H9V21M15 21V15H21',
 prev:'M15 5L8 12L15 19',next:'M9 5L16 12L9 19',undo:'M8 5L3 10L8 15M4 10H15A6 6 0 0 1 21 16V18',redo:'M16 5L21 10L16 15M20 10H9A6 6 0 0 0 3 16V18',
 pencil:'M5 15L16 4Q18 2 20 4Q22 6 20 8L9 19L3 21ZM14 6L18 10',
 reset:'M4 10A8 8 0 1 1 5 17M3 4V10H9',
 replace:'M3 3H10V10H3ZM14 14H21V21H14ZM15 3H21V10M3 14V21H9',
 size:'M4 4H9M4 4V9M20 20V15M20 20H15M4 4L20 20M15 4H20V9M4 15V20H9',
 swap:'M3 8H20L15 3M21 16H4L9 21',
 plus:'M12 4V20M4 12H20',trash:'M3 6H21M8 6V3H16V6M6 6L7 21H17L18 6M10 10V17M14 10V17',
 close:'M5 5L19 19M5 19L19 5',play:'M6 4L19 12L6 20Z',pause:'M8 5V19M16 5V19',
 corner:'M5 18L18 5M12 19L19 12',up:'M5 15L12 8L19 15',down:'M5 9L12 16L19 9',
 hand:'M4 4L10 21L13 13L21 10Z',none:'M4 4L20 20M4 20L20 4',auto:'M4 12H20M12 4V20M6 6L18 18M18 6L6 18'
};
const ico=name=>'<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[name]+'"/></svg>';
const safe=s=>String(s).replace(/[&<>"']/g,v=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[v]));
$$('[data-ico]').forEach(b=>{b.insertAdjacentHTML('afterbegin',ico(b.dataset.ico));b.title=b.getAttribute('aria-label')||b.title||b.textContent});
$('nameBtn').title='Rename tile';
let state={layouts:Object.fromEntries(keys.map(k=>[k,clone(D.profiles[k].tiles)])), order:['at-home','print-bench','departure','after-dark'], minutes:5};
const originalKeys=keys.slice();
const storeName=projectSeed.id?'paperboard.project.'+projectSeed.id:'paperboard.visual.v1';
function addProfileKey(id,c){
 keys.push(id);D.profiles[id]={...D.profiles[c.origin],label:c.label};D.thumbs[id]=D.thumbs[c.origin]
}

const overlaps=(a,b)=>a.x<b.x+b.w&&a.y<b.y+b.h&&a.x+a.w>b.x&&a.y+a.h>b.y;
const valid=a=>Array.isArray(a)&&a.length>0&&a.length<=32&&a.every((t,i)=>Object.hasOwn(D.widgets,t.kind)&&
 (!t.icon||Object.hasOwn(D.icons,t.icon)||t.icon==='none')&&(!t.title||typeof t.title==='string'&&t.title.length<=40)&&
 [t.x,t.y,t.w,t.h].every(Number.isInteger)&&t.x>=0&&t.y>=0&&t.w>=3&&t.h>=2&&t.x+t.w<=24&&t.y+t.h<=8&&!a.slice(i+1).some(u=>overlaps(t,u)));
function restoreState(s){
 if(s?.layouts)for(const k of originalKeys){
  const before=D.legacyLayouts?.[k];
  if(!Object.hasOwn(s.layouts,k)||(before&&!Object.keys(s.appearances?.[k]?.parts||{}).length&&JSON.stringify(s.layouts[k])===JSON.stringify(before)))s.layouts[k]=clone(D.profiles[k].tiles)
 }
 if(!s||!keys.every(k=>valid(s.layouts[k]))||!Array.isArray(s.order)||!s.order.length||!Number.isInteger(s.minutes)||s.minutes<1||s.minutes>1440)return false;
 const copies=s.copies||{};
 if(!Object.entries(copies).every(([id,c])=>/^copy-[0-9]+-[0-9]+$/.test(id)&&c&&typeof c.label==='string'&&originalKeys.includes(c.origin)&&valid(s.layouts[id])))return false;
 if(!s.order.every(k=>keys.includes(k)||Object.hasOwn(copies,k)))return false;
 for(const [id,c] of Object.entries(copies))addProfileKey(id,c);
 state=s;return true
}
let restored=false;
if(!onPi)try{restored=restoreState(JSON.parse(localStorage.getItem(storeName)))}catch{}
if(!restored&&projectSeed.state)restoreState(projectSeed.state);
state.copies=state.copies||{};
let current=keys.includes(state.lastProfile)?state.lastProfile:'at-home',index=Math.min(state.layouts[current].length-1,Number.isInteger(state.lastIndex)?Math.max(0,state.lastIndex):4),panel='',preview=false,playing=null,history=[],future=[],renderToken=0,drag,suppress=false,timeout;
const tiles=()=>state.layouts[current],sel=()=>tiles()[index],pname=k=>boardName(k);
const name=t=>t.title||(t.kind==='picture'?sceneFor(t.asset)?.name:t.kind==='symbol'?pretty(t.icon||'star'):'')||({'leaf-air':'Living room CO₂','climate-air':'Living room CO₂','leaf-grid':'Grid import','leaf-gap':'Living vs. outside',grid:'Grid import',room:'Living room',air:'Living room CO₂','hour-target':'This hour','net-summary':'Internet ping',agenda:'Coming up',ev:'Enyaq',printer1:'Printer 1',printer2:'Printer 2',sensor:'Workshop'})[t.kind]||D.widgets[t.kind].label;
const icon=t=>t.icon||D.widgets[t.kind].icon;
const action=(act)=>document.querySelector('[data-act="'+act+'"]');
const toast=msg=>{$('toast').textContent=msg;$('toast').hidden=false;clearTimeout(timeout);timeout=setTimeout(()=>$('toast').hidden=true,3000)};
function save(){rememberProfile();if(state.sets)syncSet();
 if(onPi){
  try{sessionStorage.setItem(piDraft,JSON.stringify({version:hub.version,project:deviceProject()}));$('saved').textContent='Draft · Apply to update the display'}
  catch{$('saved').textContent='Unsaved · Apply to keep changes on your Pi'}
  return
 }
 try{localStorage.setItem(storeName,JSON.stringify(state));$('saved').textContent='Saved in this browser · Offline draft'}
 catch{$('saved').textContent='Offline draft · Changes last until this page closes'}
}
const xpx=x=>Math.round(1360*x/24);
const pos=t=>({left:t.x/24*100+'%',top:t.y/8*100+'%',width:t.w/24*100+'%',height:t.h/8*100+'%'});
const cache=new Map();
function loadImage(id){
 if(!cache.has(id)){
  const img=new Image();img.src='data:image/png;base64,'+D.images[id];
  cache.set(id,img.decode().then(()=>img));if(cache.size>70)cache.delete(cache.keys().next().value)
 }
 return cache.get(id)
}
function paintIcon(ctx,id,x,y,d,ink){
 if(!D.icons[id])return;
 ctx.save();ctx.translate(x,y-d/2);ctx.scale(d/24,d/24);
 ctx.strokeStyle=ink;ctx.lineWidth=2;ctx.lineJoin='round';ctx.lineCap='round';ctx.stroke(new Path2D(D.icons[id]));ctx.restore()
}
// Each appearance is independent of the content, sensor bindings and geometry.
// A botanical temperature map. Each limb carries its own leaves, from its own reading.
function drawGrove(ctx,w,h,data={},style={}){
 const c=ctx;
 const finite=v=>typeof v==='number'&&Number.isFinite(v);
 const temp=['living','bedroom','outside','workshop'].map(k=>finite(data[k])?data[k]:null);
 const labels=['Living room','Bedroom','Outside','Workshop'];
 const pi=Math.PI,ratio=w/h;
 c.save();c.beginPath();c.rect(0,0,w,h);c.clip();c.fillStyle='white';c.fillRect(0,0,w,h);
 c.lineJoin='round';c.lineCap='round';
 const ink=(d,color='black')=>{c.fillStyle=color;c.fill(new Path2D(d))};
 const pen=(d,width=2,color='black')=>{c.strokeStyle=color;c.lineWidth=width;c.stroke(new Path2D(d))};
 const dot=(x,y,r,color='black')=>{c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,pi*2);c.fill()};
 const strength=i=>finite(temp[i])?Math.min(1,Math.max(0,(temp[i]+5)/35)):0;
 function text(str,x,y,maxWidth,height,face,weight,size){
  c.save();c.fillStyle='black';c.textAlign='center';c.textBaseline='alphabetic';
  let fs=size,m;
  for(let i=0;i<3;i++){
   c.font=styleFont(face,weight,Math.max(9,Math.round(fs)));
   m=c.measureText(str);
   const fit=Math.min(maxWidth/Math.max(m.width,1),height/Math.max(1,m.actualBoundingBoxAscent+m.actualBoundingBoxDescent));
   if(fit>=.99||i===2)break;fs*=fit
  }
  c.fillText(str,Math.round(x),Math.round(y+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2),maxWidth);c.restore()
 }
 function reading(i,x,y,W,H,short=false){
  const label=short?['Living','Bedroom','Outside','Workshop'][i]:labels[i];
  const num=finite(temp[i])?temp[i].toFixed(1)+'°C':'—';
  text(style.caps?label.toUpperCase():label,x,y-H*.32,W,H*.3,style.label??0,600,H*.31);
  text(num,x,y+H*.17,W,H*.52,style.font??1,style.weight||600,H*.665*(style.scale||100)/100)
 }
 let fine=true;
 function leaf(x,y,angle,len,side=1){
  c.save();c.translate(x,y);c.rotate(angle);c.scale(len/32,side*len/32);
  ink('M0 0Q2 -11 32 -3C24 3 14 13 0 0Z');
  if(fine&&len>22)ink('M1 0Q9 -3 24 -2Q14 -1 7 1Z','white');
  c.restore()
 }
 // A hand-placed spray gains leaf pairs as the temperature rises.
 function spray(i,x,y,degrees,len,scale=1,bend=.25){
  const heat=strength(i),pairs=Math.floor((1+heat*2.6)*Math.min(1,len/50));
  const a=degrees*pi/180,span=len*(.83+.17*heat),sz=scale*(.78+heat*.27);
  c.save();c.translate(x,y);c.rotate(a);
  const bow=span*bend;
  const stem=new Path2D();stem.moveTo(-2,0);stem.quadraticCurveTo(span*.5,bow,span,0);
  c.strokeStyle='black';c.lineWidth=(fine?2.2:3.2)*Math.max(.8,sz);c.stroke(stem);
  for(let n=0;n<pairs;n++){
   for(const s of [-1,1]){
    const f=.22+(.63*(n+(s===1?.45:0)))/Math.max(1,pairs-.45);
    leaf(span*f,2*bow*f*(1-f),s*(1.06-f*.30)+Math.atan(2*bend*(1-2*f)),sz*(30-f*9+(s===1?1:-1)),s)
   }
  }
  leaf(span-1,0,-Math.atan(2*bend),29*sz,bend>=0?1:-1);c.restore()
 }
 function bird(x,y,s,mirror=false){
  c.save();c.translate(x,y);c.scale(mirror?-s:s,s);
  ink('M-38 3L-18 -14C-4 -16 -7 -36 10 -34Q19 -32 20 -24L30 -21L20 -19Q15 -1 4 -3L-17 -8L-34 9L-30 1Z');
  dot(13,-27,2.25,'white');
  ink('M-18 -11Q-2 -15 7 -24Q1 -10 -18 -11Z','white');
  pen('M3 -6L5 3M-4 -5L-5 3',2.7);c.restore()
 }
 function arbor(scale){
  fine=scale>.62;
  // Slim ground lines and second growth.
  ink('M72 446Q321 442 350 433L463 434Q590 442 746 445Q640 448 555 447L382 450Q235 446 72 446Z');
  ink('M169 455Q300 452 435 455Q306 458 169 455M485 456Q576 454 660 456Q574 459 485 456M310 464L559 463Q434 467 310 464');
  for(const [x,y,a,size] of [[194,445,-102,25],[209,444,-56,20],[555,442,-118,25],[574,444,-67,27],[241,441,-70,19],[514,440,-48,20]]){
   leaf(x,y,a*pi/180,size);leaf(x,y,(a-45)*pi/180,size*.82,-1)
  }
  // Main trunk, exposed roots and four broad limbs.
  ink('M239 444Q308 432 345 409C365 390 370 359 360 319C350 274 374 245 388 217C400 192 390 172 387 141Q383 99 435 62C395 113 405 138 416 175Q436 223 408 264C390 292 387 323 411 351C442 390 427 407 469 423Q494 438 557 444Z');
  ink('M375 339C343 305 318 308 267 296C223 284 199 257 144 257Q93 257 41 272Q69 256 114 252C173 243 195 247 230 260C272 275 300 284 331 276Q345 275 347 265Q348 247 309 227Q255 204 244 176C224 142 169 141 127 144Q96 144 54 149Q129 131 205 137Q250 143 270 176C293 211 355 210 372 246Q380 258 392 233Z');
  ink('M381 295Q402 251 444 235Q493 220 506 191C526 148 579 138 637 143Q699 149 748 137C724 151 681 151 636 151Q555 147 526 194C503 241 473 239 436 270Q404 295 405 312Q450 283 504 284C574 285 593 254 632 248Q691 235 752 269Q675 245 634 257C591 268 578 299 519 302C440 306 435 331 407 363Z');
  // Upper crown and lateral offshoots.
  ink('M409 187Q387 142 331 147Q251 150 252 67Q261 137 321 131Q388 125 397 153ZM286 206Q225 208 187 194C175 189 141 189 111 204Q166 174 199 191Q232 201 281 195Z');
  ink('M414 189Q414 150 446 137Q494 119 517 62Q511 123 464 140Q427 154 424 205ZM489 230Q546 193 614 201Q672 212 708 174Q680 216 618 211Q548 203 481 245Z');
  ink('M313 286Q244 279 217 221Q223 279 305 301ZM495 287Q569 274 568 218Q582 264 522 295ZM326 138Q254 149 245 159L237 149Q274 140 310 121Z');
  ink('M387 151Q405 116 454 101Q472 96 476 75Q478 98 456 107Q416 121 400 159ZM311 143Q284 106 311 68Q294 105 327 140Z');
  // Negative-space bark, tapering to an engraved point.
  ink('M290 443Q389 414 371 340Q395 410 336 426ZM329 442Q398 417 384 351C406 409 374 430 329 442ZM423 433Q394 416 395 381Q405 418 446 434ZM494 441Q431 432 411 394Q430 438 494 441ZM378 327C357 265 435 226 400 154C449 228 367 267 378 327ZM377 339Q372 286 292 292Q354 283 377 327ZM381 310Q387 267 447 246Q395 275 381 310ZM400 342Q409 295 497 296Q418 304 400 342ZM363 263Q359 235 299 215Q364 229 363 263Z','white');
  if(fine){
   // Engraved growth lines in the bark and a small knot.
   ink('M391 356Q387 335 399 312Q395 338 405 359Q392 349 391 356M398 423Q413 435 444 443Q412 440 398 423M310 444L361 428Q341 442 310 444M369 280Q365 245 325 227Q368 243 369 280M254 271Q285 282 317 282Q284 286 254 271M408 283Q442 245 478 241Q446 249 408 283M450 305Q498 287 547 291Q495 292 450 305M394 125Q391 113 409 93Q394 114 394 125','white');
   pen('M409 377Q413 389 420 398M380 309Q384 285 407 265M334 142Q358 140 372 149M265 188Q275 205 301 214M429 334Q437 321 449 316M523 193Q533 169 554 160',1.5,'white')
  }
  if(fine)pen('M348 420Q383 401 377 376M420 416Q408 394 398 372M380 273Q399 243 406 224M415 318Q443 298 465 299M337 298Q346 299 352 305',1.8,'white');
  // Left and right fans, with separate thermometer sources.
  for(const a of [
   [0,264,161,-106,47,.9,-.1],[0,300,135,-126,40,.77,.17],[0,305,99,-78,62,1.12,.12],
   [0,327,135,-83,23,.68,-.1],[0,370,147,-116,84,.94,-.16],[0,352,104,-60,34,.78,-.16],
   [0,397,142,-92,80,.95,-.12],[0,398,107,-63,72,.86,-.16],[0,255,94,-71,43,.87,-.11],
   [0,330,133,157,36,.84,.12],[0,257,157,170,26,.77,-.21],[0,170,140,181,42,.69,.08],
   [0,115,141,167,63,.69,.05],[0,379,246,-128,75,.8,.09],
   [1,422,174,-40,64,.9,-.02],[1,449,139,-96,26,.78,.13],[1,467,131,-58,96,.86,-.23],
   [1,489,119,-9,47,.79,.12],[1,513,85,-84,41,.82,.22],[1,484,153,-38,68,1.12,.22],
   [1,512,202,-28,45,.7,-.1],[1,564,151,14,17,.61,-.13],[1,682,147,17,48,.69,.06],
   [1,429,245,-77,61,.88,.18],[1,458,235,-48,39,.77,-.2],
   [2,82,259,-154,38,1.02,-.2],[2,133,252,-131,55,1.2,-.03],[2,196,255,-109,39,1.08,-.1],
   [2,229,266,165,42,1,.14],[2,269,278,-100,42,1.15,.18],[2,276,284,87,43,.96,.06],
   [2,341,291,120,49,1.03,.14],[2,365,351,142,66,1.10,-.12],[2,324,381,-86,16,.69,-.1],
   [3,730,259,-29,24,.8,-.06],[3,694,250,-60,43,.87,.22],[3,648,251,-74,31,.88,.18],
   [3,617,258,19,63,.84,-.12],[3,586,272,-74,35,.77,.21],[3,549,284,-98,44,.87,.2],
   [3,486,285,52,44,.98,.12],[3,446,303,34,73,.96,.03],[3,415,343,48,56,.96,-.15],
   [3,493,336,71,35,.91,-.27]
  ])spray(...a);
  bird(175,187,.91,true);bird(630,201,1.08);
  if(fine){
   // Silhouettes, fruit and grass.
   ink('M546 45Q558 44 565 51Q571 40 584 39Q572 44 566 57Q557 48 546 45M526 30Q536 30 541 36Q543 28 552 25Q545 31 542 41Q535 34 526 30');
   for(const [x,y] of [[248,187],[575,161],[182,265],[296,306],[710,239],[297,108]]){
    pen('M'+x+' '+(y-10)+'q-2 7 1 12',2);dot(x+1,y+3,4.6);dot(x,y+1,1.5,'white')
   }
   for(const a of [[0,261,439,-109,24,.7,-.05],[3,547,444,-62,27,.76,.16],[0,161,446,-133,18,.65,.05],[3,605,445,-53,21,.66,-.2]])spray(...a);
   for(const [x,y,side] of [[127,445,-1],[167,446,-1],[275,437,-1],[532,442,1],[605,445,1],[667,445,1]]){
    c.save();c.translate(x,y);c.scale(side,1);
    ink('M0 0Q2 -10 12 -12Q6 -9 5 0M6 0Q13 -8 24 -4Q14 -4 10 0M-4 0Q-7 -11 -15 -17Q-5 -13 -1 0');
    c.restore()
   }
   pen('M111 445Q108 434 98 431M111 445Q115 433 125 430M674 444Q681 438 680 429M674 444Q671 433 660 427M566 444Q566 431 558 422',2.3)
  }
 }
 const wide=ratio>2.9||h<174&&ratio>2.1;
 if(wide){
  // A short strip gets four independent sprouts and a shared baseline.
  fine=h>=220;
  for(let i=0;i<4;i++){
   const cell=w/4,x=cell*(i+.5),s=Math.min(h/145,cell/175);
   if(cell>132){
    c.save();c.translate(x-cell*.34,h*.76);c.scale(s,s);
    spray(i,0,0,-87,52,.9,.14);spray(i,0,-8,-125,18,.54,-.1);pen('M-23 0H20',2.5);c.restore()
   }
   reading(i,x+(cell>132?cell*.10:0),h*.50,cell*(cell>132?.67:.90),Math.min(h*.73,cell*.52),true)
  }
 }else if(w>=330&&h>=190&&ratio>=1.14){
  const sy=h/480,sx=w/800;
  c.save();c.scale(sx,sy);arbor(Math.min(sx,sy));c.restore();
  const labelW=w*.266,labelH=Math.min(h*.215,labelW*.63);
  reading(0,w*.148,h*.158,labelW,labelH);
  reading(1,w*.851,h*.158,labelW,labelH);
  reading(2,w*.148,h*.715,labelW,labelH);
  reading(3,w*.851,h*.715,labelW,labelH)
 }else{
  // Narrow tiles retain all readings, with a botanical vignette if height allows.
  let top=0;
  if(ratio<1.17&&h>=224){
   const s=Math.min(w/800,h*.47/480);
   c.save();c.translate((w-800*s)/2,h*.017);c.scale(s,s);arbor(s);c.restore();top=h*.027+480*s
  }
  const row=(h-top)/2,cell=w/2;
  for(let i=0;i<4;i++){
   const x=cell*(i%2+.5),y=top+row*(Math.floor(i/2)+.5);
   reading(i,x,y,cell*.90,Math.min(row*.77,cell*.64),cell<125)
  }
  if(!top){
   fine=false;
   for(const [i,x,y,a] of [[0,-1,0,-154],[1,1,0,-26],[2,-1,0,154],[3,1,0,26]])
    leaf(w/2+x,h/2+y,a*pi/180,Math.min(w*.10,h*.12)*(.72+.32*strength(i)),i%2?1:-1)
  }
 }
 c.restore()
}

// Three open orbital gauges. Progress starts at the line leading to each device.
// The rising and setting body follows the daylight or night interval, independent
// of the panel's chosen background.
function drawOrbit(c,w,h,d,s,dt=new Date()){
 const ink='#000',paper='#fff',pi=Math.PI,turn=2*pi;
 const clamp=(n,a,b)=>Math.min(b,Math.max(a,n));
 const now=dt.getHours()*60+dt.getMinutes(),rise=d.sunrise??480,set=d.sunset??1080;
 const sinceRise=(now-rise+1440)%1440,dayLength=(set-rise+1440)%1440||600;
 const day=sinceRise<dayLength,phase=day?sinceRise/dayLength:(sinceRise-dayLength)/(1440-dayLength);
 const toPct=v=>v==null||v===''||!Number.isFinite(+v)?null:Math.round(clamp(+v,0,100));
 const numberSize=clamp((s.scale||100)/100,.55,1.5),labelSize=s.labelZoom||1,detailSize=s.detailZoom||1;
 const tracks=[
  {name:d.carName||'Enyaq',value:d.charge,a:232,b:209,anchor:-148,end:190},
  {name:d.printer1Name||'Printer 1',value:d.print1,a:148,b:129,anchor:0,end:43},
  {name:d.printer2Name||'Printer 2',value:d.print2,a:190,b:169,anchor:148,end:-103}
 ].map((track,i)=>{
  const p=toPct(track.value),data={...track,i,p,name:String(track.name).toUpperCase(),pct:p==null?'—':p+'%'};
  if(p===null)return {...data,major:'No reading',detail:'',extra:''};
  if(i===0)return {...data,major:vehicleKm(d)+' km',detail:d.charging>0?+Number(d.charging).toFixed(1)+' kW':'Unplugged',extra:d.target!=null?d.target+'% target':''};
  const job=printReport(d,i);
  return {...data,major:p===100?'Complete':job.left+' left',detail:'Layer '+job.layer+'/'+job.layers,extra:job.bed!=null?'Bed '+job.bed+'°C':''}
 });
 const dot=(x,y,r,col=ink)=>{c.beginPath();c.arc(x,y,r,0,turn);c.fillStyle=col;c.fill()};
 function path(pts,width=2,color=ink,fill=null){
  c.beginPath();c.moveTo(...pts[0]);for(let i=1;i<pts.length;i++)c.lineTo(...pts[i]);
  if(fill){c.closePath();c.fillStyle=fill;c.fill()}
  if(width>0){c.lineWidth=width;c.strokeStyle=color;c.stroke()}
 }
 function text(v,x,y,W,H,sz,font,weight=600,align='left'){
  if(!v||W<2||H<2)return;
  c.save();const size=Math.max(10,Math.floor(sz));
  c.font=styleFont(font??0,weight,size);
  let m=c.measureText(v);
  const fit=Math.min(1,W/Math.max(1,m.width),H/Math.max(1,m.actualBoundingBoxAscent+m.actualBoundingBoxDescent));
  c.font=styleFont(font??0,weight,Math.max(9,Math.floor(size*fit)));
  m=c.measureText(v);c.textAlign=align;c.fillStyle=ink;
  c.fillText(v,x,Math.round(y+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)*.5),W);
  c.restore()
 }
 // A dark disc distinguishes Printer 2 from Printer 1 in both the key and map.
 function badge(x,y,r,t){
  c.save();dot(x,y,r+2,paper);dot(x,y,r,ink);dot(x,y,r*.91,paper);
  const span=r*(t.i?1.36:1.49)*clamp(s.symbolZoom||1,.72,1.075);
  drawReadingIcon(c,t.i?'printer':'car',x-span/2,y-span/2,span,t.p||0);
  if(t.i===2){c.globalCompositeOperation='difference';dot(x,y,r*.91,paper)}
  c.restore()
 }
 function flare(x,y,r){
  const p=Array.from({length:8},(_,i)=>[x+Math.cos(i*pi/4)*r*(i%2?.23:.82),y+Math.sin(i*pi/4)*r*(i%2?.23:1)]);
  path(p,0,ink,ink)
 }
 function world(u){
  const R=105;
  c.save();
  // The rings sit behind the sky and in front of the lake.
  function rings(near){
   c.save();c.rotate(-.34);c.lineCap='butt';
   for(const [radius,stroke,color] of [[119,24,paper],[111,2,ink],[117,5,ink],[123,2,ink],[130,4,ink]]){
    c.beginPath();c.ellipse(0,0,radius,radius*.21,0,near?0:pi,near?pi:turn);
    c.lineWidth=stroke;c.strokeStyle=color;c.stroke()
   }
   c.restore()
  }
  rings(false);dot(0,0,R+4,paper);dot(0,0,R,ink);dot(0,0,R-3.5,paper);
  c.save();c.beginPath();c.arc(0,0,R-3,0,turn);c.clip();
  const x=(phase-.5)*144,y=-25-36*Math.sin(phase*pi);
  c.save();c.lineWidth=Math.max(2.1,1/u);c.strokeStyle=ink;c.setLineDash([1.2,7]);c.beginPath();
  for(let i=0;i<=60;i++)c.lineTo(-72+144*i/60,-25-36*Math.sin(i*pi/60));
  c.stroke();c.restore();
  if(day){
   // Two banks of clouds and drifting gulls.
   for(const [a,b,r] of [[-58,-38,1],[48,-29,.83]]){
    c.save();c.translate(a,b);c.scale(r,r);c.strokeStyle=ink;c.lineWidth=2.7;c.fillStyle=paper;
    c.beginPath();c.moveTo(-27,0);c.bezierCurveTo(-26,-8,-19,-10,-12,-10);
    c.bezierCurveTo(-8,-27,9,-25,13,-12);c.bezierCurveTo(21,-13,27,-9,28,-3);c.lineTo(28,0);
    c.closePath();c.fill();c.stroke();path([[-14,7],[5,7]],2.4);c.restore()
   }
   for(const [a,b] of [[-33,-75],[36,-64],[52,-58]]){
    c.beginPath();c.moveTo(a-7,b-3);c.quadraticCurveTo(a-2,b-3,a,b+2);c.quadraticCurveTo(a+2,b-3,a+7,b-3);c.lineWidth=2.6;c.strokeStyle=ink;c.stroke()
   }
  }else{
   for(const [a,b,r] of [[-62,-60,7],[-42,-19,4],[71,-41,4],[11,-32,6],[30,-76,5],[-28,-78,4],[45,-49,4],[-71,-10,6],[57,-20,6]])flare(a,b,r);
   for(let i=1;i<=30;i++)dot(75*Math.sin(591*i),-8-74*Math.cos(73*i)**2,1.22)
  }
  dot(x,y,25,paper);
  drawReadingIcon(c,day?'sun':'moon',x-22,y-22,44);
  // Hand-cut mountains and snow ridges.
  const peaks=[[-108,7],[-87,-8],[-69,6],[-37,-21],[-28,-15],[-24,-17],[6,7],[37,-17],[42,-13],[48,-15],[75,7],[96,-6],[106,6],[110,120],[-110,120]];
  path(peaks,2,ink,ink);
  for(const ridge of [
   [[-65,8],[-37,-17],[-30,-12],[-25,-13],[-7,1],[-23,-5],[-18,2],[-31,-4],[-28,4],[-39,-6],[-56,7],[-50,-1]],
   [[16,2],[37,-13],[43,-9],[48,-11],[62,1],[47,-6],[51,2],[38,-4],[39,2],[32,-4]],
   [[-104,7],[-87,-4],[-78,4],[-89,0]]
  ])path(ridge,0,ink,paper);
  // Reflection lines mark the foreground water.
  for(const [a,b,len] of [[-100,14,109],[-48,19,124],[-33,24,85],[-61,33,102],[-86,39,63],[-77,44,94],[-18,51,76],[-63,56,56],[-30,61,96],[-57,67,67],[-48,73,33],[20,73,55],[-28,78,64],[-40,85,72],[-21,91,33]]){
   path([[a,b],[a+len,b]],b%2?2.3:4,paper)
  }
  c.restore();rings(true);c.restore()
 }
 function map(cx,cy,u,leaders=0){
  c.save();c.translate(cx,cy);c.scale(u,u);
  if(!day){
   let seed=783;
   const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
   for(let j=0;j<132;j++){
    const x=random()*416-208,y=random()*397-198;
    if(x*x+y*y>117*117&&!(x>100&&Math.abs(y)<172))dot(x,y,random()*1.45+.85)
   }
   for(const p of [[-188,-167,14],[-165,-179,6],[-181,168,7],[192,182,11],[172,-190,7],[174,201,5]])flare(...p)
  }else{
   // Fine navigation marks around the daytime map.
   for(let i=0;i<48;i++){
    const a=turn*i/48;if(Math.cos(a)>.58)continue;
    const xx=Math.cos(a),yy=Math.sin(a),len=i%6===0?9:3;
    path([[238*xx,215*yy],[(238+len)*xx,(215+len)*yy]],i%6===0?3:1.8)
   }
  }
  const stamps=[];
  tracks.forEach(t=>{
   const start=Math.asin(t.anchor/t.b),delta=Math.asin(t.end/t.b)-start+(t.i===2?turn:-turn);
   const stop=start+delta*(t.p||0)*.01;
   function rail(end,width,color,dash=[]){
    c.beginPath();c.ellipse(0,0,t.a,t.b,0,start,end,delta<0);c.lineWidth=width;c.strokeStyle=color;
    c.setLineDash(dash);c.stroke();c.setLineDash([])
   }
   rail(start+delta,10,paper);rail(start+delta,Math.max(2,1.14/u),ink,[2.5,6.8]);
   if(t.p)rail(stop,Math.max(3.4*(s.barZoom||1),1.7/u),ink);
   for(let i=1;i<=4;i++){
    const a=start+delta*i/4,px=t.a*Math.cos(a),py=t.b*Math.sin(a);
    dot(px,py,i===4?4.6:3.7);if(i===4)dot(px,py,2.1,paper)
   }
   const ox=t.a*Math.cos(start),oy=t.anchor,yy=(t.i-1)*leaders;
   if(leaders){
    const points=[[ox,oy],[Math.max(ox,185),oy],[221,yy],[236,yy]];
    path(points,8,paper);path(points,Math.max(2,1.18/u),ink)
   }
   dot(ox,oy,5.4);dot(ox,oy,2.5,paper);
   if(t.p!=null)stamps.push([t.a*Math.cos(stop),t.b*Math.sin(stop),t])
  });
  world(u);for(const [x,y,t] of stamps)badge(x,y,17.9,t);
  c.restore()
 }
 const details=t=>[t.detail,t.extra].filter(Boolean).join('  ·  ');
 const ratio=w/h;
 c.save();c.beginPath();c.rect(0,0,w,h);c.clip();c.fillStyle=paper;c.fillRect(0,0,w,h);
 c.lineJoin='round';c.lineCap='round';
 if(w>=388&&h>=215&&ratio>=1.07&&ratio<=2.44){
  const u=Math.min(w/810,h/472),cx=u*256+(w-u*810)*.15,cy=h*.5;
  const slot=Math.min(h*.314,194*u),x=cx+275*u,W=w-x-25*u;
  map(cx,cy,u,slot/u);
  tracks.forEach((t,i)=>{
   const y=cy+(i-1)*slot;
   badge(cx+236*u,y,25*u,t);
   text(t.name,x,y-slot*.292,W*.666,slot*.177,slot*.18*labelSize,s.label,700);
   text(t.pct,x+W,y-slot*.292,W*.305,slot*.19,slot*.229*numberSize,s.font,s.weight,'right');
   text(t.major,x,y,W,slot*.31,slot*.377*numberSize,s.font,s.weight);
   text(details(t),x,y+slot*.289,W,slot*.174,slot*.18*detailSize,s.body,500);
   if(i<2)path([[x,y+slot*.5],[x+W,y+slot*.5]],Math.max(1.4,u*1.7))
  })
 }else if(w>=480&&ratio>2.44){
  const u=Math.min(h/468,w*.414/512),mapW=505*u,slot=(w-mapW)/3;
  map(255*u,h*.5,u);
  tracks.forEach((t,i)=>{
   const x=mapW+(i+.5)*slot,W=slot*.87,stack=h>=235;
   const iconY=h*(stack?.165:.19),labelY=h*(stack?.363:.423);
   badge(x,iconY,Math.min(h*.118,slot*.157),t);
   const pair=t.name+'   '+t.pct;
   text(pair,x,labelY,W,h*.109,Math.min(h*.115*labelSize,W*.12),s.label,700,'center');
   text(t.major,x,h*(stack?.522:.635),W,h*.157,h*.177*numberSize,s.font,s.weight,'center');
   if(stack){
    path([[x-W*.4,h*.635],[x+W*.4,h*.635]],Math.max(1.4,u*1.7));
    text(t.detail,x,h*.73,W,h*.106,h*.109*detailSize,s.body,600,'center');
    text(t.extra,x,h*.866,W,h*.094,h*.098*detailSize,s.body,500,'center')
   }else text(details(t),x,h*.846,W,h*.111,h*.118*detailSize,s.body,500,'center')
   if(i>0)path([[x-slot/2,h*.086],[x-slot/2,h*.914]],Math.max(1.25,u*1.6))
  })
 }else{
  const u=h>=290?Math.min(w/510,h/828):0;
  if(u)map(w/2,231*u,u);
  const top=u*462,slot=(h-top)/3,margin=Math.min(22,w*.05);
  tracks.forEach((t,i)=>{
   const y=top+(i+.5)*slot,r=Math.min(w*.085,slot*.324);
   badge(margin+r,y,r,t);
   const x=margin*1.7+2*r,W=w-margin-x;
   text(t.name,x,y-slot*.216,W*.71,slot*.322,Math.min(25,slot*.345)*labelSize,s.label,700);
   text(t.pct,x+W,y-slot*.216,W*.259,slot*.34,Math.min(29,slot*.414)*numberSize,s.font,s.weight,'right');
   text(t.major,x,y+slot*.192,W>=218?W*.45:W,slot*.35,Math.min(38,slot*.41)*numberSize,s.font,s.weight);
   if(W>=218)text(W>=330?details(t):t.detail,x+W,y+slot*.192,W*.529,slot*.31,Math.min(25,slot*.34)*detailSize,s.body,500,'right')
  })
 }
 c.restore()
}

const SAMPLE_DEFAULTS={bedRH:47,rate:2.52,lightsOn:3,luxUp:36,luxDown:62,motionUp:0,motionDown:1,door:0,tvPower:26.4,rackPower:31.5,hourGoal:10,hourEstimate:5.3,wan:32,prs:2,reviews:1,issues:5,buildMin:4,buildOK:1,shortUse:38,weeklyUse:62,commits:4,charge:81,print1:36,print2:100,living:22.9,bedroom:21,outside:5.4,workshop:19.5,power:4.58,sunrise:480,sunset:1080,charging:0,target:90,co2:767,indoorRH:48,humidity:84,wind:2.2,rain:81,feels:3.9,daily:46.3,solar:0,peak:6.7};
const DEMOS={
 standard:['Original',SAMPLE_DEFAULTS],
 morning:['Morning',{living:20.1,bedroom:18.6,outside:-1.4,workshop:15.2,power:2.14,charge:97,print1:7,print2:22}],
 busy:['Busy workshop',{living:23.7,bedroom:20.4,outside:14.8,workshop:26.6,power:7.85,charge:34,print1:82,print2:55}],
 night:['Quiet night',{living:19.3,bedroom:17.2,outside:1.8,workshop:16.7,power:.78,charge:55,print1:100,print2:100}]
};
for(const key of ['morning','busy','night'])DEMOS[key][1]={...SAMPLE_DEFAULTS,...DEMOS[key][1],...({
 morning:{lightsOn:1,commits:1,shortUse:6,hourEstimate:2.2,charging:0,rain:12,wind:3.4,solar:.37,feels:-5.2,co2:535,daily:8.3,humidity:62},
 busy:{bedRH:58,lightsOn:7,luxUp:314,door:1,commits:12,prs:5,reviews:3,issues:8,shortUse:91,weeklyUse:76,buildOK:0,hourEstimate:10.8,charging:3.6,co2:1170,rain:8,wind:1.3,solar:3.75,feels:14.2,humidity:54,indoorRH:63},
 night:{bedRH:54,luxUp:0,luxDown:0,lightsOn:0,tvPower:3.1,hourEstimate:.88,commits:0,co2:612,wind:.5,solar:0,rain:11,humidity:73,feels:1.1,daily:55}
})[key]};
const DISPLAY_DEFAULTS={mode:'schedule',start:'22:00',end:'07:00',day:'theme',sleepEnabled:false,sleepStart:'23:00',sleepEnd:'07:00',values:100,labels:100,details:100,icons:100,art:100,meters:100,localTime:true,showHints:true,autoPlay:false};
state.displayAll={...DISPLAY_DEFAULTS,...state.displayAll};
const validHM=t=>typeof t==='string'&&/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(t);
const sleepTimesOK=p=>validHM(p.sleepStart)&&validHM(p.sleepEnd)&&p.sleepStart!==p.sleepEnd;
const sleepDue=(p,hm)=>p?.sleepEnabled===true&&sleepTimesOK(p)&&validHM(hm)&&(
 p.sleepStart>p.sleepEnd?hm>=p.sleepStart||hm<p.sleepEnd:hm>=p.sleepStart&&hm<p.sleepEnd);
if(!sleepTimesOK(state.displayAll)){
 const {sleepStart,sleepEnd}=DISPLAY_DEFAULTS;
 Object.assign(state.displayAll,{sleepEnabled:false,sleepStart,sleepEnd})
}
state.readings={...SAMPLE_DEFAULTS,...state.readings};
const movingWidgets=['grove','orbit','live-clock','calendar-month','day-progress','temperature-gap','print-duo','charge-ring','grid-dial'];
const two=n=>String(n).padStart(2,'0');
const localHM=dt=>two(dt.getHours())+':'+two(dt.getMinutes());
const friendlyDate=(d,long=false)=>d.toLocaleDateString('en-GB',{weekday:long?'long':'short',day:'numeric',month:long?'long':'short'});
const clockAt=(dt,add)=>localHM(new Date(dt.getTime()+add*60000));
const maxPct=n=>Math.min(100,Math.max(0,n));
const num=(v,d=1)=>Number(v).toFixed(d);
function paperMode(pref,at=new Date()){
 if(pref.mode!=='schedule')return pref.mode;
 const hm=localHM(at),{start,end}=pref;
 const dark=start>end?hm>=start||hm<end:hm>=start&&hm<end;
 return dark?'night':pref.day
}
function useDisplay(sh,pref,when){
 const mode=paperMode(pref,when);
 const modify=s=>({...s,mode:mode==='theme'?s.mode:mode,scale:s.scale*pref.values/100,labelZoom:pref.labels/100,detailZoom:pref.details/100,symbolZoom:pref.icons/100,artZoom:pref.art/100,barZoom:pref.meters/100});
 return {base:modify(sh.base),parts:Object.fromEntries(Object.entries(sh.parts||{}).map(([i,s])=>[i,modify(s)]))}
}
const rangeNow=d=>Math.round(283*d.charge/81);
function illustrativeText(k,v,d,dt,local){
 if(local&&v==='18:05')return localHM(dt);
 if(local&&v==='Wed 16 Dec')return friendlyDate(dt);
 if(local&&v.startsWith('Wednesday'))return friendlyDate(dt,true);
 if(local&&k==='next-event'&&v.startsWith('Wed 16 Dec /'))return friendlyDate(new Date(+dt+3600000))+' / In 60 min';
 if(local&&(k==='agenda'||k==='next-event')&&/^\d\d:05$/.test(v))return clockAt(dt,(Number(v.slice(0,2))-18)*60);
 if(local&&(k==='prices'||k==='forecast')){
  const shift=hh=>two((Number(hh)+dt.getHours()+6)%24);
  if(/^\d\d$/.test(v))return shift(v);
  if(/^\d\d–\d\d /.test(v))return shift(v.slice(0,2))+'–'+shift(v.slice(3,5))+v.slice(5);
  if(/^(Lowest at |12h low at )?\d\d:00$/.test(v))return v.slice(0,-5)+shift(v.slice(-5,-3))+':00'
 }
 if(['room','rooms','night','weather','sensor','departure'].includes(k)){
  const map={'22.9°C':num(d.living)+'°C','21.0°C':num(d.bedroom)+'°C','19.5 °C':num(d.workshop)+' °C','5.4°C':num(d.outside)+'°C','5.4°C outside':num(d.outside)+'°C outside'};
  if(Object.hasOwn(map,v))return map[v]
 }
 if(['grid','energy'].includes(k)&&v==='4.58 kW')return num(d.power,2)+' kW';
 if(k==='energy'&&v.includes('2.52 kr/kWh'))return num(d.rate,2)+' kr/kWh';
 if(k==='energy'&&v.includes('46.3 kWh'))return v.replace('46.3',num(d.daily));
 if(k==='air'&&v==='767 ppm')return d.co2+' ppm';
 if((k==='weather'||k==='departure')&&(v.includes('Drizzle')||v.includes('2.2 m/s'))){
  return v.replace('Drizzle',readValues(d,dt).weather.val).replace('2.2 m/s',num(d.wind)+' m/s')
 }
 if(['ev','battery','range','car','departure'].includes(k)&&d.charging>0){
  v=v.replace('0.0 kW',num(d.charging)+' kW').replace('Unplugged','Charging')
 }
 if(['battery','ev','range','departure'].includes(k)){
  if(v==='81%')return d.charge+'%';
  if(v.startsWith('283 km'))return v.replace('283 km',rangeNow(d)+' km')
 }
 if(k==='print-status'&&v==='Printing / Complete')return 'Workshop  '+num(d.workshop)+'°C';
 if(k==='printer1'||k==='printer2'){
  const {pct:percent,layer,layers,minutes,left:tm}=printReport(d,k==='printer1'?1:2);
  if(v==='36%'||v==='100%')return percent+'%';
  if(/^\d+ \/ \d+$/.test(v))return layer+' / '+layers;
  if(v==='1h 08m left')return tm+' left';
  if(v==='1h 08m')return tm;
  if(v==='19:12')return clockAt(local?dt:new Date(2026,11,16,18,5),minutes)
 }
 return v
}
function dynamicBar(k,p,d){
 const numbers={ev:d.charge,battery:d.charge,printer1:d.print1,printer2:d.print2};
 return Object.hasOwn(numbers,k)?numbers[k]:p
}
function bitClock(c,w,h,dt,t,d,s){
 const top=t.title||t.icon&&t.icon!=='none'?.16:0;
 const inner=w-2*Math.min(31,Math.round(w*.075));
 const r=Math.min(inner*.46,h*(.64-top)*.43),x=w/2,y=h*(.32+top*.5);
 c.save();c.translate(x,y);c.lineCap='round';c.strokeStyle='black';
 function hand(a,start,end,size){
  c.save();c.rotate(a*2*Math.PI);c.beginPath();c.moveTo(0,-r*start);c.lineTo(0,-r*end);c.lineWidth=size;c.stroke();c.restore()
 }
 for(let i=0;i<60;i++)hand(i/60,i%5?.94:.84,1,i%5?2:4);
 if(!t.icon&&s.icons!=='off'){
  const size=Math.min(.50*r,.42*r*s.symbolZoom);
  const angle=Math.PI*2*dt.getMinutes()/60,hr=Math.PI*2*(dt.getHours()+dt.getMinutes()/60)/12;
  let best=-1,theta=0;
  for(const a of [Math.PI,0,Math.PI/2,Math.PI*1.5]){
   const space=1-Math.max(Math.cos(a-angle),Math.cos(a-hr));
   if(space>best){theta=a;best=space}
  }
  unifiedMark(c,null,Math.sin(theta)*r*.50-size/2,-Math.cos(theta)*r*.50,size,'black',{family:s.family,reading:{icon:'sky'},d,dt})
 }
 hand(dt.getMinutes()/60,0,.77,5);hand((dt.getHours()+dt.getMinutes()/60)/12,0,.55,8);
 c.fillStyle='white';c.beginPath();c.arc(0,0,5,0,Math.PI*2);c.fill();c.lineWidth=4;c.stroke();c.restore()
}
function drawLiving(c,w,h,t,s,d,dt){
 const k=t.kind; c.save();
 const zoom=s.artZoom||1;
 if(zoom!==1&&['grove','orbit','charge-ring','grid-dial'].includes(k)){
  c.translate((1-zoom)*w/2,(1-zoom)*h/2);c.scale(zoom,zoom)
 }
 const pad=Math.min(24,w*.08),width=w-2*pad;
 function label(text,x,y,limit,size,type='detail',align='c'){
  let f=type==='value'?s.font:type==='head'?s.label:s.body;
  const z=type==='value'?s.scale/100:type==='head'?s.labelZoom:s.detailZoom;
  typeFit(c,String(text),x,y,limit,Math.max(13,Math.round(size*z)),f,type==='value'?s.weight:type==='head'?700:500,align,'#000',Math.max(13,size*.95))
 }
 const labelTop=(text)=>{
  const icon=t.icon==='none'||s.icons==='off'?null:t.icon||smartHeader(t,d,dt)?.[0];
  const sz=Math.min(29,h*.13,w*.085),iz=Math.min(h*.21,sz*s.symbolZoom),off=icon?iz+6:0;
  if(icon)smartInk(c,t,icon,pad,h*.146,iz,'#000',d,dt,s.family);
  label(s.caps?(t.title||text).toUpperCase():t.title||text,pad+off,h*.146,width*(k==='day-progress'?.43:1)-off,sz,'head','l')
 };
 if(k==='grove'||k==='orbit'){
  const cap=t.title||t.icon&&t.icon!=='none'?Math.min(h*.15,52):0;
  if(cap){
   const txt=t.title||D.widgets[k].label,a=cap*.64;
   if(t.icon&&t.icon!=='none')unifiedMark(c,t.icon,pad,cap/2,a,'black',{family:s.family,d,dt});
   label(txt,w/2,cap/2,w-pad*2-2*a,cap*.7,'head');c.translate(0,cap)
  }
  if(k==='grove')drawGrove(c,w,h-cap,d,s);
  else drawOrbit(c,w,h-cap,d,s,dt)
 }else if(k==='live-clock'){
  const custom=Boolean(t.title||t.icon&&t.icon!=='none'||!t.icon&&s.icons!=='off'&&w>=213);
  if(custom)labelTop(sunDetails(d,dt).lit?'Daylight':'Night');
  label(localHM(dt),w/2,h*(custom?.49:.39),width,Math.min(h*(custom?.47:.59),w*.39),'value');
  label(friendlyDate(dt),w/2,h*.815,width,Math.min(h*.19,36))
 }else if(k==='day-progress'){
  const minutes=dt.getHours()*60+dt.getMinutes(),fraction=minutes/1440;
  labelTop('Today');
  label(friendlyDate(dt),w-pad,h*.146,width*.54,Math.min(h*.13,27),'detail','r');
  label(localHM(dt),pad,h*.515,width*.55,Math.min(h*.445,w*.27),'value','l');
  label(Math.floor(fraction*100)+'% of day',w-pad,h*.55,width*.41,Math.min(h*.17,35),'detail','r');
  meter(c,[pad,h*.838,width,Math.min(22,h*.115)*(s.barZoom||1),fraction*100,24],s)
 }else if(k==='calendar-month'){
  labelTop(dt.toLocaleDateString('en-GB',{month:'long',year:'numeric'}));
  const year=dt.getFullYear(),month=dt.getMonth(),first=(new Date(year,month,1).getDay()+6)%7,last=new Date(year,month+1,0).getDate(),step=width/7,dy=h*.72/(Math.ceil((first+last)/7)+1);
  for(let j=0;j<7;j++)label('MTWTFSS'[j],pad+(j+.5)*step,h*.245+dy/2,step*.8,dy*.68,'head');
  for(let j=0;j<last;j++){
   const x=pad+((first+j)%7+.5)*step,y=h*.245+(1.5+Math.floor((first+j)/7))*dy;
   label(j+1,x,y,step*.86,dy*.72);
   if(j+1===dt.getDate()){
    c.save();c.globalCompositeOperation='difference';c.fillStyle='white';c.fillRect(x-step*.46,y-dy*.49,step*.92,dy*.98);c.restore()
   }
  }
 }else if(k==='temperature-gap'){
  labelTop('Inside vs. outside');
  const diff=d.living-d.outside;
  label((diff>0?'+':'')+num(diff)+'°C',pad,h*.48,width,Math.min(h*.385,93),'value','l');
  label(diff===0?'Same temperature':diff>0?'Warmer inside':'Cooler inside',pad,h*.81,width,Math.min(h*.15,31),'detail','l')
 }else if(k==='print-duo'){
  labelTop('Print jobs');
  for(const [i,reading] of [d.print1,d.print2].entries()){
   const y=h*(.35+i*.37);label(i?'Printer 2':'Printer 1',pad,y,width*.61,Math.min(32,h*.145),'head','l');
   label(reading+'%',w-pad,y,width*.36,h*.16,'value','r');
   meter(c,[pad,y+h*.135,width,h*.075*(s.barZoom||1),reading,20],s)
  }
 }else if(k==='charge-ring'||k==='grid-dial'){
  const ev=k==='charge-ring',value=ev?d.charge:d.power,pct=ev?value:value*10;
  labelTop(ev?'Enyaq charge':'Grid import');
  const r=Math.min(width*.43,h*.329),x=w/2,y=h*.605;
  c.lineCap='round';c.strokeStyle='#000';
  const arc=(from,to,size)=>{c.beginPath();c.arc(x,y,r,from,to);c.lineWidth=size;c.stroke()};
  const from=Math.PI*.8,length=Math.PI*1.4;
  arc(from,from+length,2);
  if(pct>0)arc(from,from+length*maxPct(pct)/100,Math.max(4,r*.13*(s.barZoom||1)));
  for(let j=0;j<=10;j++){
   const a=from+length*j/10;c.beginPath();c.moveTo(x+Math.cos(a)*r*.8,y+Math.sin(a)*r*.8);c.lineTo(x+Math.cos(a)*r*.87,y+Math.sin(a)*r*.87);c.lineWidth=2;c.stroke()
  }
  label(ev?value+'%':num(value,2),x,y,r*1.46,r*.62,'value');
  label(ev?rangeNow(d)+' km':'kW',x,y+r*.52,r*1.46,r*.32)
 }
 c.restore()
}

// Solid silhouettes, hand-drawn cutouts and enlarged details for small one-bit displays.
// Positions are the top-left corner of a square. The containing tile supplies the paper.
function drawReadingIcon(c,id,x,y,size,v=0){
 if(!(size>0))return;
 const tiny=size<36,rich=size>=55,pi=Math.PI,K='#000',W='#fff';
 const value=Number.isFinite(+v)?+v:0,unit=a=>Math.max(0,Math.min(1,a)),frac=unit(value/100);
 const pen=tiny?6.8:5.35;
 c.save();
 c.translate(x,y);c.scale(size/100,size/100);
 c.beginPath();c.rect(0,0,100,100);c.clip();
 c.lineJoin=c.lineCap='round';c.setLineDash([]);
 function fill(path,col=K){c.fillStyle=col;c.fill(typeof path==='string'?new Path2D(path):path)}
 function ink(path,w=pen,col=K){
  c.strokeStyle=col;c.lineWidth=w;c.stroke(typeof path==='string'?new Path2D(path):path)
 }
 function shape(path,col=W,w=pen){const p=new Path2D(path);fill(p,col);ink(p,w)}
 function disk(a,b,r,col=K,ry=r){const p=new Path2D();p.ellipse(a,b,r,ry,0,0,2*pi);fill(p,col)}
 function roundBox(a,b,w,h,r,col=K){
  if(w<=0||h<=0)return;
  const p=new Path2D();p.roundRect(a,b,w,h,Math.min(r,w/2,h/2));fill(p,col)
 }
 function spark(a,b,r,col=K){
  c.save();c.translate(a,b);c.scale(r/10,r/10);
  fill('M0 -10 Q1 -1 10 0 Q1 1 0 10 Q-1 1 -10 0 Q-1 -1 0 -10Z',col);
  c.restore()
 }
 function radial(a,b,r,rr,n=8,stroke=pen){
  const p=new Path2D();
  for(let i=0;i<n;i++){
   const u=i*2*pi/n;
   p.moveTo(a+Math.cos(u)*r,b+Math.sin(u)*r);p.lineTo(a+Math.cos(u)*rr,b+Math.sin(u)*rr)
  }
  ink(p,stroke)
 }
 function sprout(a,b,sc){
  c.save();c.translate(a,b);c.scale(sc,sc);
  fill('M-14 10Q-22 -7 -6 -12Q6 -14 14 -21C20 -6 16 13 -9 13Q-4 3 6 -5Q-7 0 -14 10Z');
  ink('M-18 17Q-14 8 -7 3',tiny?6:4);c.restore()
 }
 switch(id){
  case 'temperature':{
   const cold=value<=4,cool=value<16,hot=value>=25;
   // The liquid and the weather cue are independent. Values outside the scale still have a cue.
   fill('M16 21A16 16 0 0 1 48 21V53A24 24 0 1 1 16 53Z');
   fill('M23 21A9 9 0 0 1 41 21V59H23Z',W);
   disk(32,71.5,17,W);
   const top=59-unit((value+15)/53)*41;
   roundBox(28,top,8,69-top,4);
   disk(32,71.5,12.5);
   if(rich){
    disk(26.5,66.5,2.5,W);
    ink('M18 26H21M18 39H21M18 51H21',2.3,W)
   }
   if(cold){
    for(let i=0;i<6;i++){
     c.save();c.translate(74,30);c.rotate(i*pi/3);
     ink(tiny?'M0 0V-21':'M0 0V-22M-6 -16L0 -10L6 -16',tiny?6.5:4.8);
     c.restore()
    }
    if(!tiny){spark(67,63,8);disk(85,69,3.5);disk(71,85,3)}
   }else if(cool){
    ink('M58 23H78C95 23 92 6 81 11M58 36H85C98 36 96 56 83 53',tiny?7:5.7);
    sprout(75,76,.78)
   }else if(!hot){
    disk(74,30,12);radial(74,30,18.5,21.5,8,tiny?6:4.6);
    sprout(76,76,.83)
   }else{
    fill('M76 8C81 26 48 34 59 59Q64 72 76 72C95 72 101 54 89 29Q89 38 82 41Q91 23 76 8Z');
    fill('M74 46Q77 53 83 57Q89 63 80 73H70Q63 64 74 46Z',W);
    if(rich)fill('M62 8Q67 21 58 22Q53 18 62 8Z')
   }
   break
  }
  case 'sun':{
   // Alternating short and long rays leave a white moat around the face.
   for(let i=0;i<(tiny?8:12);i++){
    c.save();c.translate(50,50);c.rotate(i*pi*2/(tiny?8:12));
    ink('M0 -36V-'+(i%2?42:46),tiny?8:6);c.restore()
   }
   disk(50,50,29);
   disk(40.5,45,3.6,W,6);disk(59.5,45,3.6,W,6);
   ink('M40 59Q50 71 60 59',tiny?5.8:4.9,W);
   if(rich)ink('M30 54L32 52M66 54L68 52',2.2,W);
   break
  }
  case 'moon':{
   fill('M58 7C29 2 6 22 6 50C6 94 67 115 92 64C47 81 24 30 58 7Z');
   if(!tiny){
    ink('M15 49Q19 55 24 49M32 51Q37 57 41 51',4,W);
    ink('M23 62Q27 69 33 64',3.6,W)
   }else ink('M17 50Q22 58 30 51',5.8,W);
   spark(71,26,tiny?19:16);spark(86,47,10);
   if(!tiny){disk(54,47,3.7);disk(91,16,2.5)}
   break
  }
  case 'sunrise':
  case 'sunset':{
   const up=id==='sunrise';
   ink('M50 8V33',pen+1);
   ink(up?'M36 21L50 7L64 21':'M36 20L50 34L64 20',pen+1);
   ink('M8 63H92M23 76H77M38 88H62');
   fill('M24 62A26 22 0 0 1 76 62Z');
   ink('M11 40L18 45M89 40L82 45M25 28L29 34M75 28L71 34',pen);
   break
  }
  case 'power':{
   const p=unit(Math.abs(value)/10),start=pi*.76,sweep=pi*1.48;
   const gauge=new Path2D();gauge.arc(50,50,40,start,start+sweep);
   ink(gauge,tiny?6.3:4.6);
   if(p>0){const active=new Path2D();active.arc(50,50,40,start,start+p*sweep);ink(active,11)}
   disk(50+Math.cos(start+sweep*p)*40,50+Math.sin(start+sweep*p)*40,7.4);
   if(rich)for(let i=0;i<=10;i++){
    const a=start+sweep*i/10;
    disk(50+Math.cos(a)*30,50+Math.sin(a)*30,1.7)
   }
   fill('M62 23L27 61H45L36 96L73 49H53Z');
   break
  }
  case 'battery':{
   roundBox(4,23,83,54,11);roundBox(89,39,8,22,3);
   roundBox(11,30,69,40,5,W);
   roundBox(15,34,61*frac,32,3);
   if(value<=15&&value>0)ink('M44 39V49M44 60H44.1',6.2);
   else if(value>=100){ink('M33 49L42 57L58 42',6,W);spark(84,12,10);spark(11,87,9)}
   break
  }
  case 'car':{
   roundBox(10,65,15,25,5);roundBox(75,65,15,25,5);
   fill('M8 76Q6 74 6 68V55Q6 49 13 43L21 22Q24 13 35 13H65Q76 13 79 22L87 43Q94 49 94 55V68Q94 76 87 76Z');
   ink('M8 38H16M84 38H92',8);
   fill('M21 43L28 23Q28 21 34 21H66Q72 21 72 23L79 43Z',W);
   const bars=frac>=1?5:frac>0?Math.max(1,Math.min(4,Math.round(5*frac))):0;
   if(tiny)roundBox(29,27,42*frac,11,2);
   else for(let i=0;i<bars;i++)roundBox(30+8.4*i,26,5.8,12,1.5);
   ink('M17 56L29 59M71 59L83 56',7,W);
   if(!tiny)fill('M55 49L40 60H49L45 71L60 57H52Z',W);
   else roundBox(41,60,18,6,2,W);
   if(value>=100)spark(86,13,11);
   break
  }
  case 'printer':{
   roundBox(7,7,86,88,8);roundBox(15,16,70,66,3,W);
   const z=79-38*frac;
   const top=z-15;
   roundBox(12,top-5,76,5,1);roundBox(36,top-9,28,12,2);
   fill('M41 '+(top+2)+'h18l-6 8h-6Z');
   if(value>0){
    c.save();c.beginPath();c.rect(20,z,60,80-z);c.clip();
    fill('M26 79V70H31Q36 60 46 57L40 41Q45 38 51 42L66 57Q63 65 68 70H74V79Z');
    if(!tiny)ink('M26 71H73M26 63H73M26 55H73M26 47H73',rich?2:2.8,W);
    c.restore()
   }
   if(rich){disk(79,89,2.5,W);roundBox(14,87,16,4,1.5,W)}
   break
  }
  case 'filament':{
   // Two flanges, a hollow axis and the unwound tail.
   disk(66,47,23,K,39);
   disk(66,47,17,W,33);
   roundBox(26,21,43,53,4);disk(65,47.5,12,K,26.5);
   ink('M64 71Q68 87 77 87Q88 86 95 70',pen);
   for(let i=tiny?1:0;i<3;i+=tiny?2:1)ink('M'+(47+i*9)+' 20q16 27 0 55',tiny?5:3.5,W);
   disk(27,47,23,K,39);disk(27,47,16,W,32);
   disk(27,47,10,K,18);disk(27,47,4,W,8);
   break
  }
  case 'humidity':{
   const drop=new Path2D('M50 7C46 20 16 44 16 61A34 32 0 1 0 84 61C84 44 54 20 50 7Z');
   c.save();c.clip(drop);
   const y=93-frac*87;
   fill('M7 '+y+'q18 -10 43 0t43 0V96H7Z');
   if(frac>.5)ink('M29 65Q31 76 43 79',6,W);
   c.restore();ink(drop);
   break
  }
  case 'wind':{
   ink('M9 35H52C74 35 72 10 57 10Q48 10 47 19M17 51H79C99 51 97 25 82 26M7 67H48C68 67 67 89 52 89Q42 89 42 81',pen+1);
   sprout(82,78,.72);break
  }
  case 'rain':{
   fill('M24 58C3 58 -3 30 22 26C31 2 62 3 71 24C99 18 105 58 79 58Z');
   ink('M29 69L19 85M51 69L38 91M73 69L63 85',pen+1.8);
   if(!tiny)ink('M31 29Q37 17 50 20',4.2,W);
   break
  }
  case 'air':{
   sprout(50,31,1.15);
   ink('M12 49Q26 40 44 49Q66 61 88 47M9 65Q24 56 45 65Q65 77 91 63M16 81Q28 73 45 81Q64 91 83 79',pen);
   if(!tiny){disk(81,22,5);disk(17,32,3.5)}
   break
  }
  case 'clock':{
   const m=arguments.length>5?value:610;
   disk(50,50,45);disk(50,50,38,W);
   radial(50,50,30,34,tiny?4:12,tiny?5:3.8);
   for(const [f,r,w] of [[m/720,19,8],[m/60,26,6]]){
    c.save();c.translate(50,50);c.rotate(f*2*pi);ink('M0 0V-'+r,w);c.restore()
   }
   disk(50,50,5);break
  }
  case 'calendar':{
   roundBox(7,16,86,75,10);roundBox(14,38,72,46,3,W);
   ink('M30 9V26M70 9V26',9);
   if(value>=1&&value<=31){
    c.save();c.font='bold 46px Barlow,sans-serif';c.textAlign='center';c.textBaseline='alphabetic';c.fillStyle=K;
    const label=String(Math.round(value)),m=c.measureText(label);
    c.fillText(label,50,61+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2,61);c.restore()
   }else for(let j=0;j<6;j++)roundBox(23+j%3*21,46+Math.floor(j/3)*18,12,12,2);
   break
  }
  case 'cost':{
   disk(45,48,39);
   disk(45,48,32,W);
   ink('M26 30V64M26 54L42 39M32 49L43 64M52 40V64M52 49Q56 40 65 40',tiny?6.35:5.5);
   if(!tiny){spark(84,15,10);spark(83,80,12)}
   break
  }
  case 'chip':{
   for(let i=0;i<4;i++){
    c.save();c.translate(50,50);c.rotate(i*pi/2);
    ink('M-19 -43V-29M0 -43V-29M19 -43V-29',pen);c.restore()
   }
   roundBox(16,16,68,68,9);roundBox(24,24,52,52,4,W);
   roundBox(30,70-frac*40,40,40*frac,2);
   break
  }
  case 'link':{
   c.save();c.translate(50,50);c.rotate(-pi*.25);
   ink('M-8 -19H-31A19 19 0 0 0 -31 19H-8M8 -19H31A19 19 0 0 1 31 19H8M-19 0H19',10);
   c.restore();break
  }
  default: spark(50,50,44)
 }
 c.restore()
}

// Day and night traverse the same horizon. Each arc starts at the previous
// configured transition, so the moon can continue smoothly across midnight.
function drawSkyClock(c,w,h,t={},s={},d={},dt=new Date()){
 const pi=Math.PI,black='#000',white='#fff';
 const timeValue=(n,fallback)=>Number.isInteger(n)&&n>=0&&n<1440?n:fallback;
 let rise=timeValue(d.sunrise,480),set=timeValue(d.sunset,1080);
 if(rise===set){rise=480;set=1080}
 const now=dt.getHours()*60+dt.getMinutes(),span=(set-rise+1440)%1440;
 const day=(now-rise+1440)%1440<span;
 const duration=day?span:1440-span,left=((day?set:rise)-now+1440)%1440;
 const fraction=1-left/duration;
 const digits=n=>String(n).padStart(2,'0');
 const hm=n=>digits(Math.floor(n/60))+':'+digits(n%60);
 const elapsed=n=>n<60?n+'m':Math.floor(n/60)+'h'+(n%60?' '+digits(n%60)+'m':'');
 const timing=(day?'Sunset':'Sunrise')+' in '+elapsed(left);
 const total=(day?'Daylight':'Night')+' '+elapsed(duration);
 const shortDate=friendlyDate(dt),time=localHM(dt);
 const size=s.scale?s.scale/100:1,detail=s.detailZoom||1,head=s.labelZoom||1;
 const label=str=>s.caps?str.toUpperCase():str;
 const paint=(path,colour=black)=>{c.fillStyle=colour;c.fill(new Path2D(path))};
 const pen=(path,stroke=2,colour=black)=>{c.lineWidth=stroke;c.strokeStyle=colour;c.stroke(new Path2D(path))};
 const dot=(x,y,r,colour=black)=>{c.beginPath();c.arc(x,y,r,0,pi*2);c.fillStyle=colour;c.fill()};
 const stroke=(x,y,u,v,thick=2,colour=black)=>{
  c.lineWidth=thick;c.strokeStyle=colour;c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()
 };
 function text(str,x,y,W,H,fs,kind='body',align='c'){
  const feature=kind==='value',title=kind==='label',clock=kind==='clock';
  const face=clock||feature?s.font??0:title?s.label??0:s.body??0;
  const wt=clock||feature?s.weight||600:title?600:500;
  typeFit(c,title?label(str):str,x,y,W,fs*(clock||feature?size:title?head:detail),face,wt,align,black,H)
 }
 // An independent sun or moon marker. Its outer silhouette stays round
 // regardless of the horizon's perspective or the parent tile's proportions.
 function marker(x,y,r){
  c.save();c.translate(x,y);
  dot(0,0,r*1.52,white);
  if(day){
   dot(0,0,r*(r<10?.65:.82));
   if(r>=10){dot(0,0,r*.82-2.4,white);dot(0,0,r*.82-4.6)}
   const rays=r<10?8:12;
   for(let j=0;j<rays;j++){
    c.rotate(pi*2/rays);
    const length=j%2?r*1.22:r*1.41;
    stroke(0,-r,0,-length,Math.max(1.5,r*.11))
   }
  }else{
   c.rotate(-.24);
   dot(0,0,r*1.12);
   dot(r*.54,-r*.25,r*.963,white);
   sparkle(r*.73,-r*.47,r*.34);
   if(r>15)dot(r*.79,r*.14,r*.073)
  }
  c.restore()
 }
 function sparkle(x,y,r){
  c.save();c.translate(x,y);c.scale(r,r);
  paint('M0 -1Q.08 -.09 .8 0Q.08 .1 0 1Q-.08 .1 -.8 0Q-.08 -.09 0 -1Z');
  c.restore()
 }
 function pine(x,y,height){
  c.save();c.translate(x,y);c.scale(height/32,height/32);
  paint('M-1 0V-6L-10 -5L-4 -12L-8 -11L-3 -18L-6 -17L-2 -25L-3 -24L0 -32L4 -23L2 -24L6 -16L3 -17L8 -10L5 -11L10 -5L1 -6V0Z');
  c.restore()
 }
 function horizon(x0,y0,boxW,boxH){
  const scale=Math.max(.55,Math.min(1,s.artZoom||1));
  const W=Math.min(boxW,boxH*3.48)*scale,H=Math.min(boxH,boxW/1.33)*scale;
  const x=x0+(boxW-W)*.5,y=y0+(boxH-H)*.5;
  const large=W>=260&&H>=104;
  const fine=W>=400&&H>=145;
  c.save();c.translate(x,y);
  c.beginPath();c.rect(0,0,W,H);c.clip();
  const r=Math.min(H*.099,W*.066);
  const arc=p=>[W*(.113+.774*p), H*(.164+(large?.259:.21)*(1-Math.sin(pi*p)))];
  const [sx,sy]=arc(fraction);
  const stars=[[.146,.09,4],[.051,.21,8],[.305,.063,7],[.386,.389,5],[.225,.29,4],[.554,.343,7],[.714,.095,4],[.886,.15,7],[.954,.336,4],[.68,.304,4],[.477,.429,4]];
  if(!day){
   for(const [ax,ay,q] of stars){
    if(q<7&&!large)continue;
    if(q>4)sparkle(ax*W,ay*H,Math.max(4,H*q/180));
    else dot(ax*W,ay*H,Math.max(1.1,H*.0066))
   }
  }else if(large){
   for(const [ax,ay,f] of [[.437,.352,.95],[.489,.403,.65],[.530,.331,.75]]){
    c.save();c.translate(W*ax,H*ay);const bird=f*Math.max(.72,H/200);
    c.scale(bird,bird);c.rotate(-.1);
    paint('M-14 -5Q-7 -6 0 0Q5 -6 14 -4Q5 -3 0 4Q-6 -2 -14 -5');c.restore()
   }
  }
  // Dashes track the interval. Ticks divide it into quarters.
  const segments=4*Math.max(3,Math.round(W/37));
  for(let j=0;j<=segments;j++){
   const [u,v]=arc(j/segments);
   if(j%(segments/4)===0)dot(u,v,Math.max(1.7,H*.012));
   else if(j<segments){
    const [a,b]=arc((j+.28)/segments);
    stroke(u,v,a,b,Math.max(1.15,H*.0075))
   }
  }
  marker(sx,sy,r);
  c.save();c.scale(W/600,H/240);
  const lw=Math.max(1.9,1.12*240/H);
  // Fjord, snowfields and dark ridges cut against a white sky.
  const peaks='M10 178L28 162L57 155L73 147L99 149L121 126L137 126L169 96L194 118L204 119L216 131L226 123L249 145L268 151L289 169L311 156L332 150L343 137L352 139L380 112L396 115L414 98L438 129L448 129L470 148L490 143L521 160L536 158L562 172L590 181L590 186L10 186Z';
  paint(peaks);pen(peaks,lw);
  paint('M75 166L120 130L139 130L169 101L163 126L148 129L128 149L137 135L113 151L118 142ZM171 102L192 122L202 123L222 145L204 137L190 130L189 135Z',white);
  paint('M191 162L225 128L243 146L223 139L227 146L217 143L206 157ZM234 156L257 151L273 161L248 156Z',white);
  paint('M307 178L345 143L353 144L379 116L376 135L363 139L355 149L357 143L337 157L339 152ZM380 117L393 122L414 103L409 127L399 127L382 151L385 135L372 151L385 125ZM418 108L435 133L448 134L466 149L446 141L441 143L429 134ZM451 163L490 148L481 158L469 158L464 165Z',white);
  if(fine){
   for(const path of ['M165 140L175 119L174 130','M161 147L129 164L152 145','M185 135L206 151L201 150','M247 162L260 162L280 177','M361 151L349 161L355 154','M395 140L378 168L387 159','M412 151L416 134L421 147L417 142','M403 147L410 130L405 136L390 153','M447 154L426 140L439 154'])paint(path,white)
  }
  pen('M103 188Q188 157 256 177Q286 185 300 185Q358 163 407 165Q476 162 525 184',lw+1,white);
  // Foreground shoulders lead into calm water.
  const banks='M1 151Q41 157 81 172L127 178L153 189L209 197L259 200L198 203L112 200L111 208L25 216L12 213L51 208L2 207Z M598 155Q561 152 513 166L494 166L457 181L433 183L414 190L336 193L442 199L521 205L547 216L597 217Z';
  pen(banks,lw*1.8,white);paint(banks);
  for(const [x,y,n] of [[89,180,36],[73,175,54],[98,181,29],[128,191,28],[36,173,47],[23,172,65],[561,169,40],[578,177,60],[540,177,35],[449,188,27],[433,193,18]]){
   if(!large&&n<35||W<190&&x>45&&x<545)continue;
   pine(x,y,n)
  }
  if(large){
   for(const [x,y,n] of [[51,174,25],[62,173,38],[115,183,26],[142,192,23],[158,198,16],[172,198,15],[184,201,10],[416,194,15],[462,187,16],[539,180,24],[595,172,36],[551,174,17]])pine(x,y,n);
   // A boathouse keeps the shoreline legible at distance.
   c.fillStyle=white;c.fillRect(473,151,56,28);
   const house='M467 158L485 140L519 140L534 158L530 158L530 180L471 180L471 158Z';
   pen(house,lw*1.9,white);paint(house);
   paint('M473 169V159L485 146L497 159V176H473ZM496 145L516 145L526 156H506Z',white);
   paint('M480 176V161H490V176Z');
   c.fillStyle=white;c.fillRect(505,162,7,8);c.fillRect(517,162,7,8);
   if(fine){
    pen('M509 143V134H514V143',3);
    if(!day&&Math.abs(sx-W*.85)>r*1.5)pen('M512 129C492 118 527 118 504 103',2)
   }
  }
  // Water and ripples. A short stack of moving glints reflects the sky marker.
  for(const [a,b,k] of [[209,269,190],[293,387,189],[260,326,195],[171,237,212],[134,153,212],[456,521,218],[511,533,226],[99,136,222],[174,296,231],[195,228,237],[58,87,219],[385,456,228],[364,400,222],[463,499,223]]){
   if(!large&&b-a<40)continue;
   stroke(a,k,b,k,lw)
  }
  const reflected=600*sx/W;
  for(let i=0;i<(large?5:3);i++){
   const width=23-i*3,u=reflected+(i%2?4:-3),v=207+i*6;
   stroke(u-width,v,u+width,v,lw+2,white);
   stroke(u-width,v,u+width,v,lw)
  }
  c.restore();c.restore()
 }
 function transitionIcon(x,y,r,rising){
  const z=r/16;
  c.save();c.translate(x,y);c.scale(z,z);
  pen('M-16 8H16M-10 13H10M-8 8A8 8 0 0 1 8 8M-15 1L-12 3M15 1L12 3',2.4);
  pen(rising?'M0 -4V-15M-5 -10L0 -15L5 -10':'M0 -15V-4M-5 -9L0 -4L5 -9',2.6);
  c.restore()
 }
 function endpoint(x,y,W,H,rising,compact=false){
  const at=hm(rising?rise:set);
  if(compact){
   const r=Math.min(W*.13,H*.31)*Math.min(1.2,s.symbolZoom||1),gap=Math.max(3,r*.56);
   c.font=styleFont(s.font??0,s.weight||600,Math.max(12,Math.floor(H*.72*size)));
   const m=c.measureText(at);
   const width=Math.min(W*.97-2*r-gap,m.width*Math.min(1,H*.72/(m.actualBoundingBoxAscent+m.actualBoundingBoxDescent))+1);
   const start=x-(width+2*r+gap)*.5;
   transitionIcon(start+r,y,r,rising);
   text(at,start+2*r+gap,y,width,H*.72,H*.72,'value','l')
  }else{
   const r=Math.min(W*.14,H*.145)*Math.min(1.2,s.symbolZoom||1);
   transitionIcon(x,y-H*.35,r,rising);
   text(rising?'Sunrise':'Sunset',x,y-H*.045,W,H*.20,H*.23,'label');
   text(at,x,y+H*.282,W,H*.285,H*.345,'value')
  }
 }
 function summary(x,y,W,H,full=true){
  if(full){
   text(total,x-W*.48,y,W*.42,H*.73,H*.685,'body','l');
   text(timing,x+W*.48,y,W*.53,H*.73,H*.697,'label','r')
  }else text(timing,x,y,W*.96,H*.72,H*.67,'label')
 }
 function dial(x,y,W,H){
  text(time,x,y-H*.166,W,H*.57,H*.735,'clock');
  text(shortDate,x,y+H*.337,W,H*.245,H*.26,'body')
 }
 c.save();c.beginPath();c.rect(0,0,w,h);c.clip();c.lineJoin='round';c.lineCap='round';
 const title=t.title,mark=t.icon&&t.icon!=='none'&&s.icons!=='off'?t.icon:null;
 const cap=title||mark?Math.min(h*.148,45):0;
 const pad=Math.max(5,Math.min(w*.046,h*.049,21));
 if(cap){
  const icon=Math.min(cap*.74,cap*.67*(s.symbolZoom||1));
  if(mark)unifiedMark(c,mark,title?pad:(w-icon)/2,cap*.53,icon,black,{family:s.family,d,dt});
  if(title)text(title,w/2,cap*.53,w-2*pad-(mark?icon*2+10:0),cap*.76,cap*.74,'label');
  c.translate(0,cap)
 }
 const W=w-pad*2,H=h-cap-pad*1.1;
 c.translate(pad,pad*.55);
 if(w>=404&&h>=240&&W/H<=2.16){
  dial(W*.5,H*.164,W*.46,H*.31);
  endpoint(W*.115,H*.166,W*.216,H*.31,true);
  endpoint(W*.885,H*.166,W*.216,H*.31,false);
  horizon(0,H*.328,W,H*.533);
  summary(W*.5,H*.937,W,H*.111)
 }else if(w<404&&(h>=240||w<=235&&h>=180)){
  dial(W*.5,H*.145,W*.94,H*.274);
  horizon(0,H*.293,W,H*.428);
  endpoint(W*.235,H*.791,W*.46,H*.116,true,true);
  endpoint(W*.765,H*.791,W*.46,H*.116,false,true);
  summary(W*.5,H*.928,W,H*.122,false)
 }else{
  const events=W>=447&&W/H>=2.56,wide=W/H>=5.5;
  const textWidth=W*(events?wide?.225:.292:.453);
  dial(textWidth*.5,H*.35,textWidth,H*.632);
  summary(textWidth*.5,H*.841,textWidth,H*.214,false);
  if(events){
   const r=W*(wide?.285:.244);
   const viewWidth=W-textWidth-r-W*.044;
   horizon(textWidth+W*.022,0,viewWidth,H);
   endpoint(W-r*.5,H*(wide?.197:.278),r,H*.379,true,true);
   endpoint(W-r*.5,H*(wide?.563:.704),r,H*.379,false,true);
   if(wide)text(total,W-r*.5,H*.852,r,H*.214,H*.197)
  }else horizon(textWidth+W*.024,0,W-textWidth-W*.024,H)
 }
 c.restore()
}

// Reading definitions are shared by compact tiles, the inspector and the original illustrations.
const shortDuration=n=>n>=60?Math.floor(n/60)+'h '+two(n%60)+'m':n+' min';
const vehicleKm=d=>rangeNow(d);
const sunDetails=(d,at)=>{
 const rise=d.sunrise??480,set=d.sunset??1080,min=at.getHours()*60+at.getMinutes(),lit=min>=rise&&min<set;
 return {rise,set,min,lit,next:lit?set:rise,minutes:((lit?set:rise)-min+1440)%1440,icon:lit?'sun':'moon'}
};
const fromMin=n=>two(Math.floor(n/60)%24)+':'+two(n%60);
function printReport(d,index){
 const big=index===1,pct=big?d.print1:d.print2,layers=big?343:75,done=pct>=100;
 const minutes=done?0:Math.max(1,Math.round((100-pct)*(big?1.06:.68)));
 return {pct,layers,layer:Math.round(layers*pct/100),minutes,left:done?'Done':shortDuration(minutes),bed:done?23:55,nozzle:done?24:big?220:215,status:done?'Complete':'Printing'}
}
const READ_GROUPS={
 sky:['Sky & time','time sunrise sunset sunLeft date daylight dayPct skyPhase untilMidnight'],
 weather:['Weather','outside wind rain humidity feels weather skyPhase sunrise sunset'],
 rooms:['Rooms & air','living bedroom workshop co2 outside gap indoorRH meanTemp hottest coldest'],
 energy:['Electricity','grid daily cost rate watts hourCost peak solar'],
 ev:['Enyaq','charge range cable chargePower target toTarget fullRange outside'],
 p1:['Printer 1','p1pct p1layer p1left p1bed p1finish p1nozzle p1status p1remain p1total'],
 p2:['Printer 2','p2pct p2layer p2left p2bed p2finish p2nozzle p2status p2remain p2total'],
 lab:['Home lab','cpu1 cpu2 ram1 ram2 ha router bridge dns backup'],
 dev:['Development','prs issues shortUse weeklyUse shortFree weeklyFree'],
 agenda:['Calendar','date event next later weekday month week dayCount year']
};
const READ_HOME={
 sky:'sky-clock clock digital live-clock night day-progress fjord',
 weather:'weather forecast',rooms:'house room rooms air sensor grove temperature-gap',
 energy:'grid grid-dial energy prices',ev:'ev battery range car departure charge-ring orbit',
 p1:'printer1 print-duo print-status',p2:'printer2',lab:'lab services',dev:'github codex',agenda:'calendar-month date next-event agenda'
};
const READ_SPECIAL={
 'print-status':'p1pct p2pct p1left p2left p1bed p2bed','print-duo':'p1pct p2pct p1layer p2layer p1left p2left',
 orbit:'charge range p1pct p2pct p1left p2left',grove:'living bedroom outside workshop indoorRH co2',
 'temperature-gap':'gap outside living meanTemp bedroom workshop',sensor:'workshop indoorRH outside gap p1pct p2pct',
 air:'co2 indoorRH living bedroom outside gap',services:'ha router bridge dns backup cpu1',
 prices:'rate grid hourCost daily cost peak',codex:'shortUse weeklyUse shortFree weeklyFree prs issues',
 'next-event':'event next later time date week',departure:'range outside charge cable rain wind',
 'range':'range charge toTarget cable target fullRange','calendar-month':'date week weekday year dayCount month',
 'day-progress':'dayPct time untilMidnight date sunrise sunset'
};
// Field names only. Home Assistant is never contacted from an exported editor.
const HA_SEEN=new Set(('living bedroom co2 indoorRH bedRH outside lightsOn luxUp luxDown motionUp motionDown door climateBattery motionBattery fridgeGoal freezerGoal deskPrinter washLast washPower robotFilter rate todayCost daily monthEnergy monthCost highHour meter hourGoal hourEstimate tvNow tvToday tvMonth serverNow serverToday serverMonth charge target cable p2pct p2status p2nozzle p2bed p2online ha router dns internet primary secondary uptime24 uptime30 cluster').split(' '));
const HA_OFFLINE=new Set(['washPower','robotFilter']);
const DERIVED_FIELDS=new Set('meanTemp hottest coldest gap roomSpan dayPct daylight sunLeft untilMidnight toTarget fullRange range cost hourCost rateRoom targetPct shortFree weeklyFree p1remain p2remain'.split(' '));
function sourceType(k){
 if(onPi)return hubSource(k);
 return HA_OFFLINE.has(k)?'HA · unavailable':k==='charge'?'HA · last report':HA_SEEN.has(k)?'Seen in HA':DERIVED_FIELDS.has(k)?'Calculated':
 ['time','date','weekday','week','year','dayCount','month'].includes(k)?'Calendar':
 groupKeys('git').includes(k)?'GitHub example':groupKeys('ai').includes(k)?'Codex example':'Example'
}
function sampleAgenda(dt){
 const now=dt.getHours()*60+dt.getMinutes(),schedule=[[510,'Team check-in'],[600,'Project review'],[720,'Lunch'],[810,'Focus time'],[975,'Pick up supplies'],[1095,'Dinner'],[1200,'Workshop']];
 return [0,1].flatMap(day=>schedule.map(([min,title])=>({min,day,title,time:fromMin(min),delta:day*1440+min-now}))).filter(a=>a.delta>0)
}
function extraValues(put,d,dt){
 const a=sampleAgenda(dt),event=a[0],activity=sourceStats(d,dt),rate=d.rate??2.52;
 put('event','Up next',event.title,'calendar',dt.getDate());
 put('next','Starts',(event.day?'Tomorrow ':'')+event.time,'clock',event.min);
 put('later','Next block',(a[1].day?'Tomorrow ':'')+a[1].time,'clock',a[1].min);
 put('bedRH','Bedroom humidity',d.bedRH+'%','humidity',d.bedRH,'Bed RH');
 put('roomSpan','Room spread',num(Math.max(d.living,d.bedroom,d.workshop)-Math.min(d.living,d.bedroom,d.workshop))+'°C','temperature',d.living,'Spread');
 put('rate','Price / kWh',num(rate,2)+' kr','cost',0,'kr / kWh');
 put('cost','Today at current rate',num(d.daily*rate,1)+' kr','cost',0,'Est. cost');
 put('hourCost','Est. cost / hour',num(d.power*rate,2)+' kr','cost',0,'Est. / h');
 put('hourEstimate','Hour forecast',num(d.hourEstimate)+' kWh','power',d.hourEstimate,'Forecast');
 put('hourGoal','Hourly target',num(d.hourGoal)+' kWh','power',d.hourGoal,'Target');
 put('targetPct','Forecast / target',Math.round(d.hourEstimate/d.hourGoal*100)+'%','power',d.hourEstimate,'Of target');
 put('rateRoom','Forecast margin',num(d.hourGoal-d.hourEstimate)+' kWh','power',d.hourEstimate,'Margin');
 for(const [k,label,val,icon,short] of [
 ['todayCost','Cost today','95.30 kr','cost'],['monthEnergy','Month so far','932 kWh','power','Month'],
 ['monthCost','Monthly cost','1 245 kr','cost','Month'],['highHour','Highest hour','9.42 kWh','power','High hour'],['meter','Meter reading','12 349 kWh','power','Meter'],
 ['tvNow','TV equipment',num(d.tvPower)+' W','power','TV'],['tvToday','TV today','0.58 kWh','power'],['tvMonth','TV month','11.3 kWh','power'],
 ['serverNow','Rack power',num(d.rackPower)+' W','power','Rack'],['serverToday','Rack today','0.77 kWh','power'],['serverMonth','Rack month','12.3 kWh','power'],
 ['lightsOn','Lights on',d.lightsOn,'sun'],['luxUp','Upstairs light',d.luxUp+' lx','sun','Upstairs'],['luxDown','Downstairs light',d.luxDown+' lx','sun','Downstairs'],
 ['motionDown','Downstairs motion',d.motionDown?'Motion':'Clear','link','Downstairs'],['motionUp','Upstairs motion',d.motionUp?'Motion':'Clear','link','Upstairs'],
 ['door','Door contact',d.door?'Open':'Closed','link','Door'],['climateBattery','Climate battery','93%','battery'],['motionBattery','Motion battery','87%','battery'],
 ['fridgeGoal','Fridge target','3°C','temperature','Fridge'],['freezerGoal','Freezer target','−20°C','temperature','Freezer'],['deskPrinter','Desk printer','Idle','printer'],
 ['washLast','Last wash','Finished','clock','Wash'],['washPower','Washer power','—','power','Washer'],['robotFilter','Vacuum filter','—','clock','Filter'],
 ['p1online','Connection','Online','link'],['p2online','Connection','Online','link'],['p1error','Job fault','None','printer'],['p2error','Job fault','None','printer'],
 ['internet','Internet',d.wan+' ms','link'],['primary','Primary host','32 ms','link','Primary'],['secondary','Secondary host','41 ms','link','Secondary'],
 ['uptime24','Internet · 24 h','99.98%','link','24 h uptime'],['uptime30','Internet · 30 d','99.54%','link','30 d uptime'],['cluster','Cluster & backups','Up','chip','Cluster'],
 ['repo','Repository','paperboard/dashboard','link','Repo'],['branch','Branch','main','link'],
 ['commits','Commits today',activity.today,'link','Today'],['commitWeek','Commits this week',activity.week,'link','Week'],['commitTotal','Commits · 13 weeks',activity.total,'link','13 weeks'],['streak','Commit streak',activity.streak+' d','link','Streak'],
 ['prs','Open pull requests',d.prs,'link','PRs'],['issues','Open issues',d.issues,'link','Issues'],['reviews','Reviews due',d.reviews,'link','Reviews'],
 ['build','Latest build',d.buildOK?'Passed':'Failed','chip','Build'],['buildTime','Build time',d.buildMin+' min','clock','Run time']
 ]){
  const special={reviews:'pull-request',prs:'pull-request',issues:'bug',build:'test-run',commits:'commit',commitWeek:'commit',commitTotal:'merge',streak:'branch',branch:'branch',repo:'repository',door:'door',lightsOn:'light',motionUp:'motion',motionDown:'motion',washLast:'washer',fridgeGoal:'fridge',freezerGoal:'fridge',tvNow:'monitor',serverNow:'server',cluster:'server',primary:'server',secondary:'server'};
  put(k,label,val,special[k]||icon,parseFloat(val)||0,short||label)
 }
 for(const [k,n] of [['short','5h'],['weekly','Week']]){
  const used=d[k+'Use'];put(k+'Use',n+' used',used+'%','chip',used);put(k+'Free',n+' left',(100-used)+'%','chip',100-used)
 }
}
Object.assign(READ_GROUPS,{
 sensors:['Lights & motion','lightsOn door luxUp luxDown motionUp motionDown climateBattery motionBattery'],
 utility:['Appliances','fridgeGoal freezerGoal washLast deskPrinter washPower robotFilter'],
 budget:['Meter & budget','hourEstimate hourGoal targetPct rateRoom todayCost monthEnergy monthCost highHour meter'],
 plugs:['Plug power','tvNow serverNow tvToday serverToday tvMonth serverMonth'],
 network:['Network & uptime','internet dns ha router primary secondary uptime24 uptime30 cluster bridge backup'],
 git:['GitHub & Actions','commits commitWeek prs reviews issues build buildTime streak commitTotal branch repo'],
 ai:['Codex limits','shortUse weeklyUse shortFree weeklyFree'],
 play:['Pixel scenes','p1pct p2pct p1left p2left workshop time grid charge outside rain co2 living']
});
READ_GROUPS.rooms[1]+=' bedRH roomSpan';
READ_GROUPS.energy[1]+=' todayCost hourEstimate hourGoal monthEnergy';
READ_GROUPS.dev[1]+=' commits commitWeek commitTotal streak reviews build buildTime';
READ_GROUPS.p1[1]+=' p1online p1error';READ_GROUPS.p2[1]+=' p2online p2error';
Object.assign(READ_HOME,{sensors:'lights',utility:'appliances',budget:'meter-card',plugs:'plug-bank',network:'network',git:'github dev-queue pipeline',ai:'codex',play:'arcade-run pixel-village game-clock game-power game-weather game-car'});
READ_HOME.dev='code';READ_HOME.sky+=' leaf-time';READ_HOME.energy+=' leaf-grid';READ_HOME.rooms+=' leaf-air leaf-gap lounge sleep studio-room climate-air';
READ_HOME.network+=' net-summary';READ_HOME.budget+=' hour-target';
Object.assign(READ_SPECIAL,{
 'leaf-time':'time date skyPhase','leaf-air':'co2 indoorRH','leaf-grid':'grid daily','leaf-gap':'gap living outside',
 lounge:'living indoorRH co2',sleep:'bedroom bedRH', 'studio-room':'workshop roomSpan','climate-air':'co2 outside gap',
 'arcade-run':'p1pct p2pct p1left p2left','pixel-village':'outside living bedroom workshop indoorRH','game-clock':'time date workshop',
 'game-power':'grid hourCost daily rate','game-weather':'time weather wind rain','game-car':'charge range target',
 'dev-queue':'prs reviews issues build buildTime',github:'commits commitWeek commitTotal streak',pipeline:'commits commitWeek streak build',
 network:'internet dns ha router uptime24 uptime30','net-summary':'internet uptime24','hour-target':'hourEstimate hourGoal rateRoom targetPct'
});

READ_GROUPS.ha=['Home Assistant',Array.from(HA_SEEN).join(' ')];READ_HOME.ha='lights';
const readGroup=t=>artKinds.includes(t.kind)?suggestedSource(t):Object.keys(READ_HOME).find(key=>READ_HOME[key].split(' ').includes(t.kind))||'rooms';
const groupKeys=key=>READ_GROUPS[key][1].split(' ');
const defaultKeys=t=>[...new Set([...(READ_SPECIAL[t.kind]||'').split(' ').filter(Boolean),...groupKeys(readGroup(t))])];
const readPack=(keys,format='grid')=>({format,items:keys.map(key=>({key,size:100})),scale:90,art:'smart',captions:true});
const validReadout=x=>x&&['grid','list','focus'].includes(x.format)&&Array.isArray(x.items)&&x.items.length>0&&x.items.length<=8&&x.items.every(v=>v&&typeof v.key==='string');
function readValues(d,dt){
 const a={},sky=sunDetails(d,dt),rooms=[d.living,d.bedroom,d.workshop],tc=x=>num(x)+'°C';
 const put=(key,label,val,icon,v=0,short=label)=>a[key]={key,label,val:String(val),icon,v,short};
 const fmt=(opts)=>dt.toLocaleDateString('en-GB',opts);
 put('time','Local time',localHM(dt),sky.icon,sky.min,'Time');
 put('date','Date',fmt({day:'numeric',month:'short'}),'calendar',dt.getDate());
 put('dayPct','Day elapsed',Math.floor(sky.min/14.4)+'%','clock',sky.min,'Elapsed');
 put('untilMidnight','Until midnight',shortDuration(1440-sky.min),'moon',0,'Midnight in');
 put('skyPhase','Sky',sky.lit?'Daylight':'Night',sky.icon);
 put('sunrise','Sunrise',fromMin(sky.rise),'sunrise');
 put('sunset','Sunset',fromMin(sky.set),'sunset');
 put('sunLeft',sky.lit?'Until sunset':'Until sunrise',shortDuration(sky.minutes),sky.lit?'sunset':'sunrise',0,sky.lit?'Sets in':'Rises in');
 put('daylight','Day length',shortDuration(sky.set-sky.rise),'sun');
 for(const [id,name] of [['living','Living room'],['bedroom','Bedroom'],['workshop','Workshop'],['outside','Outside']])put(id,name,tc(d[id]),'temperature',d[id],id==='living'?'Living':name);
 const avg=rooms.reduce((a,b)=>a+b)/rooms.length;
 put('meanTemp','Indoor mean',tc(avg),'temperature',avg,'Mean');
 put('hottest','Warmest room',tc(Math.max(...rooms)),'temperature',Math.max(...rooms),'Warmest');
 put('coldest','Coolest room',tc(Math.min(...rooms)),'temperature',Math.min(...rooms),'Coolest');
 put('gap','Living − outside',num(d.living-d.outside)+'°C','temperature',d.living,'Difference');
 put('co2','Indoor CO₂',d.co2+' ppm','air',d.co2,'CO₂');
 put('indoorRH','Room humidity',d.indoorRH+'%','humidity',d.indoorRH,'Humidity');
 put('humidity','Outdoor humidity',d.humidity+'%','humidity',d.humidity,'Humidity');
 put('rain','Rain chance',d.rain+'%','rain',d.rain,'Rain');
 put('wind','Wind',num(d.wind)+' m/s','wind',d.wind);
 put('feels','Feels like',tc(d.feels),'temperature',d.feels);
 put('weather','Conditions',d.rain>=70?(d.outside<0?'Snow':'Drizzle'):d.rain>=30?'Cloudy':'Clear',d.rain>=30?'rain':sky.icon,d.rain,'Weather');
 put('grid','Grid import',num(d.power,2)+' kW','power',d.power,'Grid');
 put('watts','Power in watts',Math.round(d.power*1000)+' W','power',d.power,'Watts');
 put('daily','Imported today',num(d.daily)+' kWh','power',d.power,'Today');
 put('solar','Solar output',num(d.solar,2)+' kW','sun',d.solar,'Solar');
 put('peak','Peak today',num(Math.max(d.peak,d.power),2)+' kW','power',Math.max(d.peak,d.power),'Peak');
 put('rate','Price / kWh','2.52 kr','cost',0,'kr / kWh');
 put('cost','Today at current rate',num(d.daily*2.52,1)+' kr','cost',0,'Est. cost');
 put('hourCost','Est. cost / hour',num(d.power*2.52,2)+' kr','cost',0,'Est. / h');
 put('charge','Battery',d.charge+'%','battery',d.charge);
 put('range','Est. range',vehicleKm(d)+' km','car',d.charge,'Range');
 put('cable','Connection',d.charging>0?'Charging':'Unplugged','car',d.charge,'Cable');
 put('chargePower','Charging power',num(d.charging)+' kW','power',d.charging,'Charging');
 put('target','Charge limit',d.target+'%','battery',d.target,'Limit');
 put('toTarget','To limit',Math.max(0,d.target-d.charge)+' pts','battery',d.target);
 put('fullRange','Est. full range',vehicleKm({...d,charge:100})+' km','car',100,'Est. full');
 for(const n of [1,2]){
  const p=printReport(d,n),key='p'+n;
  put(key+'pct','Progress',p.pct+'%','printer',p.pct);
  put(key+'layer','Layer',p.layer+' / '+p.layers,'filament',p.pct);
  put(key+'left','Time left',p.left,'clock',sky.min,'Left');
  put(key+'bed','Bed',p.bed+'°C','temperature',p.bed);
  put(key+'finish','Finish',p.minutes?clockAt(dt,p.minutes):'Done','clock',sky.min+p.minutes);
  put(key+'nozzle','Nozzle',p.nozzle+'°C','temperature',p.nozzle);
  put(key+'status','Status',p.status,'printer',p.pct);
  put(key+'remain','Layers left',p.layers-p.layer,'filament',p.pct,'Remaining');
  put(key+'total','Total layers',p.layers,'filament',p.pct,'Layers')
 }
 for(const [key,title,v] of [['cpu1','Node 1 CPU',17],['cpu2','Node 2 CPU',12],['ram1','Node 1 RAM',46],['ram2','Node 2 RAM',57]])put(key,title,v+'%','chip',v,title.slice(-3)+' '+title[5]);
 for(const [key,title,v] of [['ha','Home Assistant',12],['router','Router',15],['bridge','House bridge',18],['dns','Pi-hole',14],['backup','Backup mirror',17]])put(key,title,v+' ms','link',v,key==='ha'?'HA':title);
 put('shortUse','5h used','38%','chip',38);put('weeklyUse','Week used','62%','chip',62);
 put('shortFree','5h left','62%','chip',62);put('weeklyFree','Week left','38%','chip',38);
 put('prs','Pull requests',2,'link',0,'PRs');put('issues','Issues',5,'link');
 put('event','Up next','Team check-in','calendar',dt.getDate());
 put('next','Starts',clockAt(dt,60),'clock',sky.min+60);
 put('later','Next block',clockAt(dt,120),'clock',sky.min+120);
 put('weekday','Weekday',fmt({weekday:'long'}),'calendar',dt.getDate());
 put('month','Month',fmt({month:'long'}),'calendar',dt.getDate());
 const day=new Date(Date.UTC(dt.getFullYear(),dt.getMonth(),dt.getDate())),dayNo=Math.floor((+day-Date.UTC(dt.getFullYear(),0,1))/86400000)+1;
 day.setUTCDate(day.getUTCDate()+4-(day.getUTCDay()||7));
 const week=Math.ceil(((day-Date.UTC(day.getUTCFullYear(),0,1))/86400000+1)/7);
 put('week','Week',week,'calendar',dt.getDate());put('dayCount','Day of year',dayNo,'calendar',dt.getDate(),'Day');put('year','Year',dt.getFullYear(),'calendar',dt.getDate());
 extraValues(put,d,dt);
 if(onPi)hubValues(a);
 else for(const t of Object.values(state.layouts).flat()){
  for(const f of t.readout?.items||[])a[f.key]??={key:f.key,label:f.label||pretty(f.key),short:f.label||pretty(f.key),icon:'link',val:'—',v:0}
 }
 return a
}
function readLabel(m,items,narrow=false){
 const label=narrow?m.short:m.label;
 if(['humidity','indoorRH'].includes(m.key)&&items.some(a=>a.key===(m.key==='humidity'?'indoorRH':'humidity')))return m.key==='humidity'?'Outdoor RH':'Indoor RH';
 if(!/^p[12]/.test(m.key))return label;
 const n=m.key[1];
 return items.some(i=>!i.key.startsWith('p'+n))?((n==='1'?(narrow?'BIG':'Printer 1'):'Printer 2')+' · '+label):label
}

// A tile can hold independent readings without creating new dashboard grid cells.
function readLayout(width,height,n,format){
 const box=(x,y,w,h,row=false)=>({x,y,w,h,row});
 if(n<=1)return [box(0,0,width,height)];
 if(format==='focus'){
  const side=width/height>1.38;
  const lead=side?box(0,0,width*.43,height):box(0,0,width,height*(n>5?.32:.415));
  const rest=readLayout(side?width-lead.w:width,side?height:height-lead.h,n-1,n<=4&&side?'list':'grid');
  if(rest.some(r=>r.h<(r.row?22:33)||r.w<49)){
   const compact=readLayout(width,height,n,'grid');
   compact[0].highlight=true;
   return compact
  }
  return [lead,...rest.map(r=>({...r,x:r.x+(side?lead.w:0),y:r.y+(side?0:lead.h)}))]
 }
 let cols=1,best=-Infinity;
 for(let i=1;i<=n;i++){
  const rows=Math.ceil(n/i),r=(width/i)/(height/rows),empty=i*rows-n;
  const score=-Math.abs(Math.log(r/(format==='list'?4.45:1.55)))-empty*.43-(format==='list'?(i-1)*.42:0);
  if(score>best){best=score;cols=i}
 }
 const rows=Math.ceil(n/cols),rects=[];
 for(let i=0;i<n;i++){
  const row=Math.floor(i/cols),count=Math.min(cols,n-row*cols),w=width/count,h=height/rows;
  rects.push(box((i%cols)*w,row*h,w,h,format==='list'&&w/h>1.6))
 }
 return rects
}
function readHeader(t,cfg){
 if(t.title)return t.title;
 const src=cfg.items.map(a=>a.key);
 if(src.every(k=>k.startsWith('p1')))return 'Printer 1';
 if(src.every(k=>k.startsWith('p2')))return 'Printer 2';
 if(src.every(k=>groupKeys('ev').includes(k))&&src.some(k=>['charge','range','target','toTarget','cable','chargePower'].includes(k)))return 'Enyaq';
 return ''
}
function drawReadings(c,w,h,t,s,d,dt){
 const bank=readValues(d,dt),cfg=t.readout,items=cfg.items.filter(m=>Object.hasOwn(bank,m.key));
 if(!items.length)return;
 const count=items.length,header=readHeader(t,cfg),z=cfg.scale/100||1;
 const pad=Math.max(3,Math.round(Math.min(w,h)*.036)),wantTitle=!!header||t.icon&&t.icon!=='none';
 const cap=wantTitle?Math.min(h*.20,Math.max(20,Math.min(53,w*.152,h*.149))):0;
 const thick=Math.min(s.stroke,3),sep=s.internal==='branch'||s.internal==='stars'?'dots':s.internal;
 const tw=w-pad*2,th=h-pad*2-cap;
 c.save();c.translate(pad,pad);
 if(cap){
  const big=!!header&&s.headers==='tag',sz=Math.min(cap*.66,tw*.16)*Math.min(1.18,s.symbolZoom);
  const mark=t.icon&&t.icon!=='none'&&s.icons!=='off',ink=big?'white':'black';
  if(big){c.fillStyle='black';c.fillRect(0,0,tw,cap*.91)}
  const left=Math.min(10,tw*.04),offset=mark?sz+7:0;
  if(mark)unifiedMark(c,t.icon,left,cap*.46,sz,ink,{family:s.family,d,dt});
  typeFit(c,s.caps?header.toUpperCase():header,left+offset,cap*.46,tw-left*2-offset,cap*.71*s.labelZoom,s.label,700,'l',ink,cap*.68);
  if(!big)line(c,'solid',0,cap-1,tw,cap-1,thick)
 }
 c.translate(0,cap);
 const rects=readLayout(tw,th,count,cfg.format);
 rects.forEach(({x,y,w:W,h:H,row,highlight},idx)=>{
  const a=items[idx],m=bank[a.key];
  if(x>0)line(c,sep,x,y+2,x,y+H-2,thick);
  if(y>0)line(c,sep,x+2,y,x+W-2,y,thick);
  c.save();c.translate(x,y);c.beginPath();c.rect(1,1,W-2,H-2);c.clip();
  const margin=Math.max(2,Math.min(W*.064,H*.09,19)),aw=W-2*margin,ah=H-2*margin;
  const narrow=aw<156||row&&aw<300,caption=cfg.captions!==false;
  const raw=a.label||readLabel(m,items,narrow),label=s.caps?raw.toUpperCase():raw;
  const factor=(a.size||100)/100*z*s.scale/100;
  const badges=a.icon!=='none'&&cfg.art!=='off'&&s.icons!=='off'&&W>=101&&H>=40&&t.icon!=='none';
  const loud=cfg.art==='large'||cfg.art==='smart'&&(count===1||cfg.format==='focus'&&idx===0);
  const side=badges&&!row&&loud&&aw/ah>1.35;
  const top=badges&&!row&&loud&&!side&&ah>=98;
  const iconSize=badges?Math.min(
    top?Math.min(aw*.67,ah*.44):side?Math.min(aw*.29,ah*.72):row?Math.min(ah*.75,aw*.115):Math.min(ah*.32,aw*.20,45),
    (top||side?158:58)*s.symbolZoom)*Math.min(1,Math.max(.7,s.symbolZoom)):0;
  const glyph=iconSize>=16?iconSize:0;
  const iconAt=(xx,yy)=>{if(glyph)unifiedMark(c,a.icon||null,xx,yy,glyph,'black',{family:s.family,reading:m,d,dt})};
  const value=(xx,yy,max,font,align,Hmax)=>typeFit(c,m.val,xx,yy,max,Math.min(150,font)*factor,s.font,s.weight,align,'black',Hmax);
  const title=(xx,yy,max,font,align,Hmax)=>{if(caption)typeFit(c,label,xx,yy,max,font*s.labelZoom*Math.sqrt(z),s.label,600,align,'black',Hmax)};
  if(row){
   const off=glyph?glyph+Math.max(4,aw*.023):0;
   iconAt(margin,H/2);
   title(margin+off,H/2,aw*.49-off,Math.min(ah*.64,aw*.087,36),'l',ah*.78);
   value(W-margin,H/2,caption?aw*.485:aw-off,Math.min(ah*.92,aw*.15),'r',ah*.86)
  }else if(top||side){
   const gap=side?glyph+margin:0,iconH=top?glyph+margin*.5:0;
   const A=ah-iconH,B=aw-gap,X=margin+gap+B/2,Y=margin+iconH;
   iconAt(top?(W-glyph)/2:margin,top?margin+glyph/2:H/2);
   title(X,Y+A*.205,B,Math.min(A*.32,B*.18,46),'c',A*.32);
   value(X,Y+A*(caption?.67:.5),B,Math.min(A*(caption?.63:.88),B*.48),'c',A*(caption?.56:.84))
  }else{
   const header=caption||glyph>0;
   const cy=margin+ah*.209,off=glyph?glyph+Math.min(8,aw*.04):0;
   iconAt(caption?margin:(W-glyph)/2,cy);
   title(margin+off,cy,aw-off,Math.min(ah*.34,aw*.17,40),'l',ah*.31);
   value(margin,margin+ah*(header?.685:.50),aw,Math.min(ah*(header?.65:.9),aw*.43),'l',ah*(header?.56:.85))
  }
  if(highlight){c.globalCompositeOperation='difference';c.fillStyle='white';c.fillRect(0,0,W,H)}
  c.restore()
 });
 c.restore()
}
function smartHeader(t,d,dt){
 if(t.icon)return null;
 const kind=t.kind,sky=sunDetails(d,dt);
 if(['night','clock','digital','date','live-clock','day-progress','sky-clock'].includes(kind))return [sky.icon,sky.min];
 if(['room','rooms','sensor','weather','temperature-gap'].includes(kind))return ['temperature',kind==='weather'?d.outside:kind==='sensor'?d.workshop:d.living];
 if(kind==='departure')return [d.rain>=50?'rain':sky.icon,d.rain];
 if(['ev','battery','range','car','charge-ring'].includes(kind))return [kind==='battery'||kind==='charge-ring'?'battery':'car',d.charge];
 if(kind==='printer1'||kind==='printer2')return ['printer',kind==='printer1'?d.print1:d.print2];
 if(kind==='grid'||kind==='energy'||kind==='grid-dial')return ['power',d.power];
 if(kind==='air')return ['air',d.co2];
 if(kind==='calendar-month')return ['calendar',dt.getDate()];
 return null
}
function smartInk(c,t,mark,x,y,sz,ink,d,dt,family){
 const header=smartHeader(t,d,dt);
 const signal=header||smartHeader({...t,icon:null},d,dt);
 unifiedMark(c,header?null:mark,x,y,sz,ink,{family,reading:signal?{icon:signal[0],v:signal[1]}:null,d,dt})
}

// All coordinates in these drawings are relative to a single tile.
function folioText(c,s){
 return (text,x,y,width,size,tier='main',align='c',height=size,ink='black')=>{
  const main=tier==='main',heading=tier==='title',zoom=main?s.scale/100:heading?s.labelZoom:s.detailZoom;
  return typeFit(c,String(heading&&s.caps?String(text).toUpperCase():text),x,y,width,size*zoom,main?s.font:heading?s.label:s.body,main?s.weight:heading?600:500,align,ink,height)
 }
}
function drawSprig(c,x,y,L,flip){
 c.save();c.translate(x,y);c.scale(flip*L/50,L/50);c.fillStyle=c.strokeStyle='#000';c.lineWidth=2.3;c.lineCap='round';
 c.stroke(new Path2D('M1 5 Q27 6 48 -4'));
 for(const [px,py,r] of [[5,5,-.71],[12,5,.48],[20,3,-.87],[29,2,.38],[35,0,-1.03],[40,-1,-.36]]){
  c.save();c.translate(px,py);c.rotate(r);
  c.fill(new Path2D('M0 0 Q5 -7 15 0 Q6 6 0 0'));c.restore()
 }
 c.restore()
}
function drawLeafPage(c,w,h,t,s,d,dt){
 const T=folioText(c,s),day=sunDetails(d,dt).lit,delta=d.living-d.outside;
 const [heading,hero,note,mark]={
  'leaf-time':[day?'Daylight':'Night',localHM(dt),friendlyDate(dt),day?'sun':'moon'],
  'leaf-air':['Living room CO₂',d.co2+' ppm',d.indoorRH+'% humidity','air'],
  'leaf-grid':['Grid import',num(d.power,2)+' kW',num(d.daily)+' kWh today','power'],
  'leaf-gap':['Living vs. outside',(delta>0?'+':'')+num(delta)+'°C',Math.abs(delta)<.05?'Same temperature':delta>0?'Warmer inside':'Cooler inside','temperature']
 }[t.kind],label=t.title||heading;
 const a=Math.min(w/284,h/240),ornament=s.icons!=='off'&&t.icon!=='none',z=Math.min(a*39*s.symbolZoom,h*.18);
 if(ornament){
  const L=Math.min(41*a*s.artZoom,w*.185);
  if(t.icon||t.kind==='leaf-time')unifiedMark(c,t.icon,w*.5-z/2,h*.147,z,'black',{family:s.family,reading:{icon:mark},d,dt});
  else{
   const x=w/2,y=h*.145;
   drawSprig(c,x+z*.64,y,L,1);drawSprig(c,x-z*.64,y,L,-1);
   unifiedMark(c,({'leaf-air':'air-flow','leaf-grid':'bolt','leaf-gap':'thermometer'})[t.kind],x-z/2,y,z,'black',{family:s.family,d,dt})
  }
 }
 T(label,w/2,(ornament?.313:.235)*h,w*.94,30*a,'title','c',.144*h);
 T(hero,w/2,h*.57,w*.91,69*a,'main','c',h*.254);
 T(note,w/2,h*.833,w*.94,30*a,'detail','c',h*.162)
}
function roomVignette(c,x,y,width,height,room,stroke){
 c.save();c.translate(x,y);const z=Math.min(width/280,height/132);c.scale(z,z);c.translate(-140,-132);
 c.lineJoin=c.lineCap='round';c.lineWidth=Math.max(2.75,stroke);c.strokeStyle=c.fillStyle='#000';
 function path(q,fill=''){const p=new Path2D(q);if(fill){c.fillStyle=fill;c.fill(p)}c.stroke(p)}
 function rect(x,y,w,h,r=0,ink='white'){const p=new Path2D();p.roundRect(x,y,w,h,r);c.fillStyle=ink;c.fill(p);c.stroke(p)}
 function leafpot(x,y,z){
  c.save();c.translate(x,y);c.scale(z,z);
  path('M0 -34 Q1 -78 -15 -88 M1 -28 Q3 -62 19 -69 M0 -25 Q-5 -52 -28 -56 M0 -30 Q6 -46 30 -46 M0 -40 Q0 -89 12 -98');
  for(let [a,b,r] of [[-3,-64,-2.16],[2,-73,-1.17],[4,-51,-.66],[-8,-44,-2.64],[5,-37,-.29]]){
   c.save();c.translate(a,b);c.rotate(r);path('M0 0Q13 -15 35 0 Q14 12 0 0Z','black');c.restore()
  }
  path('M-20 -30L-15 0H15L20 -30Z','white');rect(-22,-34,44,7,2);c.restore()
 }
 if(room===0){
  rect(106,4,62,39);path('M110 37L128 18L139 28L146 22L164 37Z','black');rect(147,11,6,6,3,'black');
  path('M38 47V128 M23 129H53');path('M17 49L26 17H49L59 49Z','black');path('M52 49V62');
  rect(72,110,8,20,1,'black');rect(202,110,8,20,1,'black');
  rect(67,65,150,46,13);path('M142 65V96');
  rect(60,82,18,35,7,'black');rect(205,82,18,35,7,'black');rect(78,96,127,21,5);
  rect(78,108,127,9,2,'black');path('M142 96V106');
  path('M81 77L101 71L112 90L89 95Z','black');path('M172 90L179 69L200 76L192 95Z','white');
  leafpot(248,130,.67)
 }else if(room===1){
  rect(107,5,66,50);rect(112,10,56,40,0,'black');path('M139 6V53M106 31H173');
  c.strokeStyle='white';path('M139 10V49 M112 31H167');c.strokeStyle='black';
  rect(120,17,6,6,3,'white');
  rect(24,96,35,34,2);rect(221,96,35,34,2);
  for(const X of [41,239]){
   path('M'+X+' 88v8');c.save();c.translate(X,65);path('M-15 20L-10 0H10L15 20Z','black');rect(-3,42,6,2,1,'black');c.restore()
  }
  rect(70,70,140,55,6,'black');rect(80,77,56,23,6);rect(144,77,56,23,6);
  path('M75 92H205L218 112V127H62V112Z','white');path('M63 112H217M72 128V130M208 128V130');
  path('M110 92L106 112V126H128V112L130 92Z','black')
 }else{
  rect(28,16,94,52,2);for(let i=0;i<7;i++)for(let j=0;j<3;j++){c.fillStyle='black';c.fillRect(37+i*12,27+j*14,3,3)}
  rect(49,25,7,34,2,'black');rect(40,24,30,8,2,'black');rect(92,33,6,26,1,'black');
  path('M91 33L85 27L86 21L95 27L102 21L104 28L98 34Z','black');
  rect(22,95,235,8,1,'black');rect(31,104,62,25);path('M31 116H93 M53 109H71M53 122H71');rect(239,101,8,28,0,'black');
  rect(147,23,81,71,5,'black');rect(154,30,67,57,2);rect(154,38,67,4,0,'black');rect(177,34,18,15,2,'black');path('M186 49V53');
  path('M167 82L173 72L184 68L184 61L197 61L202 71L210 82Z','black');path('M160 83H213');
  rect(37,84,42,10,2);rect(46,76,41,8,2,'black');rect(104,78,16,16,1);path('M120 80H126V90H120')
 }
 c.restore()
}
function drawClimateRoom(c,w,h,t,s,d,dt){
 const i=['lounge','sleep','studio-room'].indexOf(t.kind),key=['living','bedroom','workshop'][i];
 const T=folioText(c,s),unit=Math.min(w/320,h/480),orn=h>185&&w>=145,px=Math.max(10,Math.min(24,w*.074));
 if(orn){
  c.save();c.lineWidth=4*unit+1;c.lineCap='round';c.strokeStyle=c.fillStyle='black';
  const top=.058*h,b=.198*h;
  c.beginPath();c.moveTo(px,b);c.lineTo(w/2,top);c.lineTo(w-px,b);c.stroke();
  c.lineWidth=Math.max(1.5,2.35*unit);
  c.beginPath();c.moveTo(px+10*unit,b+9*unit);c.lineTo(w/2,top+14*unit);c.lineTo(w-px-10*unit,b+9*unit);c.stroke();
  if(i!==1){const x=i===0?w*.25:w*.75; c.fillRect(x-9*unit,top+5*unit,18*unit,(b-top)*.435);c.fillRect(x-12*unit,top,24*unit,6*unit)}
  c.beginPath();c.arc(w*.5,h*.16,Math.max(3,10*unit),0,Math.PI*2);c.stroke();
  c.beginPath();c.moveTo(w/2-9*unit,h*.16);c.lineTo(w/2+9*unit,h*.16);c.moveTo(w/2,h*.16-9*unit);c.lineTo(w/2,h*.16+9*unit);c.stroke();
  roomVignette(c,w*.5,h*.921,w*.88*Math.min(1.04,s.artZoom),h*.261*Math.min(1.07,s.artZoom),i,3.3);
  c.fillStyle='#000';c.fillRect(px,h*.921,w-2*px,4);c.restore()
 }
 const f=orn?unit:Math.min(w/320,h/230);
 const mark=t.icon&&t.icon!=='none'&&s.icons!=='off',iz=mark?32*f:0,y=(orn?.304:.17)*h;
 if(mark)unifiedMark(c,t.icon,px,y,iz,'black',{family:s.family,d,dt});
 T(t.title||['Living room','Bedroom','Workshop'][i],w/2+iz*.5,y,w*.88-iz,36*f,'title','c',h*.119);
 T(num(d[key])+'°C',w/2,(orn?.442:.493)*h,w*.888,84*f,'main','c',h*(orn?.168:.27));
 const diff=d.workshop-d.living;
 T(i===2?(diff>0?'+':'')+num(diff)+'° vs. living':(i?d.bedRH:d.indoorRH)+'% humidity',w/2,(orn?.582:.81)*h,w*.87,29*f,'detail','c',h*.119)
}
function drawClimateAir(c,w,h,t,s,d,dt){
 const T=folioText(c,s),q=Math.min(w/340,h/480),z=Math.min(w*.27,88*q*s.symbolZoom);
 const show=s.icons!=='off'&&t.icon!=='none';
 const pad=w*.073,gap=d.living-d.outside;
 const rows=[[t.title||'Living room CO₂',d.co2+' ppm','air',d.co2],['Outdoor temp.',num(d.outside)+'°C','temperature',d.outside],['Living vs. outside',(gap>0?'+':'')+num(gap)+'°C','temperature',gap]];
 rows.forEach(([label,v,icon,value],i)=>{
  const mid=(i+.5)*h/3;
  if(i)line(c,s.internal,pad,i*h/3,w-pad,i*h/3,Math.min(2,s.stroke));
  const x=show?pad+z+w*.052:pad,limit=w-x-pad;
  if(show)unifiedMark(c,i===0?t.icon:i===2?'home':null,pad,mid,z,'black',{family:s.family,reading:{icon,v:value},d,dt});
  T(label,x,mid-h*.066,limit,29*q,'title','l',h*.076);
  T(v,x,mid+h*.047,limit,60*q,'main','l',h*.128)
 })
}

// Two tiny worlds for a one-bit display. Art and lettering are original raster drawings.
const inkArcade=(()=>{
 const B='#000',P='#fff',round=Math.round,lo=Math.min,hi=Math.max,clip=(n,l,r)=>hi(l,lo(r,n));
 const letters={
 A:[14,17,17,31,17,17,17],B:[30,17,17,30,17,17,30],C:[15,16,16,16,16,16,15],D:[30,17,17,17,17,17,30],
 E:[31,16,16,30,16,16,31],F:[31,16,16,30,16,16,16],G:[15,16,16,23,17,17,14],H:[17,17,17,31,17,17,17],
 I:[31,4,4,4,4,4,31],J:[31,2,2,2,2,18,12],K:[17,18,20,24,20,18,17],L:[16,16,16,16,16,16,31],
 M:[17,27,21,21,17,17,17],N:[17,25,21,19,17,17,17],O:[14,17,17,17,17,17,14],P:[30,17,17,30,16,16,16],
 Q:[14,17,17,17,21,18,13],R:[30,17,17,30,20,18,17],S:[15,16,16,14,1,1,30],T:[31,4,4,4,4,4,4],
 U:[17,17,17,17,17,17,14],V:[17,17,17,17,17,10,4],W:[17,17,17,21,21,27,17],X:[17,17,10,4,10,17,17],
 Y:[17,17,10,4,4,4,4],Z:[31,1,2,4,8,16,31],
 0:[14,17,17,17,17,17,14],1:[4,12,4,4,4,4,14],2:[30,1,1,14,16,16,31],3:[30,1,1,14,1,1,30],
 4:[2,6,10,18,31,2,2],5:[31,16,16,30,1,1,30],6:[14,16,16,30,17,17,14],7:[31,1,2,4,8,8,8],
 8:[14,17,17,14,17,17,14],9:[14,17,17,15,1,1,14],'%':[25,25,2,4,8,19,19],
 '-':[0,0,0,15,0,0,0],'.':[0,0,0,0,0,3,3],'°':[6,9,6,0,0,0,0],':':[0,3,3,0,3,3,0],' ':[0,0,0,0,0,0,0]
 };
 function words(c,s,v,x,y,w,h,opts={}){
  let {label=false,bold=true,align='c',ink=B,bitmap=true,zoom=1}=opts;
  const txt=String(v),str=txt.toUpperCase(),chars=[...str];
  if(!bitmap||!chars.every(a=>letters[a])||h<13||!['arcade','village','studio',undefined].includes(s.preset)){
   typeFit(c,s.caps?str:txt,x,y,w,h*1.19*zoom,label?s.label??0:s.font??0,bold?s.weight||700:500,align,ink,h);return
  }
  const widths=chars.map(a=>a==='.'||a===':'||a===' '?3:a==='°'?5:6);
  const n=widths.reduce((a,b)=>a+b,0)-1;
  if(w/n<1.5){typeFit(c,txt,x,y,w,h*zoom,s.font??0,600,align,ink,h);return}
  const d=lo(h/7*lo(1,zoom),w/(n+.4)),tx=lo(d,h/7*.9);
  const dy=lo(d*1.3,h/7*lo(1,zoom));
  const wt=bold&&d>=2.75?round(d*.24):0;
  const X=align==='l'?x:align==='r'?x-n*tx:x-n*tx/2;
  const Y=round(y-3.5*dy);
  let offset=0;
  c.fillStyle=ink;
  chars.forEach((ch,i)=>{
   const cols=widths[i]-1;
   letters[ch].forEach((bits,row)=>{
    for(let j=0;j<cols;j++)if(bits&(1<<(cols-j-1))){
     const xx=round(X+(offset+j)*tx),yy=round(Y+row*dy);
     c.fillRect(xx,yy,round(X+(offset+j+1)*tx)-xx+wt,round(Y+(row+1)*dy)-yy+wt)
    }
   });
   offset+=cols+1
  })
 }
 // Work in logical pixels. Integer spans avoid cracks where repeated elements touch.
 function world(W,H){
  const can=document.createElement('canvas');can.width=W;can.height=H;
  const g=can.getContext('2d'),m=g.createImageData(W,H),data=new Uint8Array(W*H);
  function box(x,y,w,h,k=1){
   const a=hi(0,round(x)),b=lo(W,round(x+w)),e=lo(H,round(y+h));
   if(a>=b)return;
   for(let r=hi(0,round(y));r<e;r++)data.fill(k,r*W+a,r*W+b)
  }
  function dot(x,y,k=1){x=round(x);y=round(y);if(x>=0&&x<W&&y>=0&&y<H)data[y*W+x]=k}
  function pen(x,y,u,v,k=1,r=1){
   const n=hi(1,Math.ceil(hi(Math.abs(u-x),Math.abs(v-y))));
   for(let i=0;i<=n;i++)box(x+(u-x)*i/n,y+(v-y)*i/n,r,r,k)
  }
  function disk(x,y,rx,ry=rx,k=1){
   for(let j=-ry;j<=ry;j++){
    const u=round(rx*Math.sqrt(1-j*j/((ry+.2)*(ry+.2))));
    box(x-u,y+j,u*2+1,1,k)
   }
  }
  function star(x,y,k=1,n=2){box(x-n,y,2*n+1,1,k);box(x,y-n,1,2*n+1,k);if(n>=3)box(x-1,y-1,3,3,k)}
  function sprite(rows,x,y,k=1){
   rows.forEach((r,j)=>{for(let i=0;i<r.length;i++)if(r[i]!=='.')dot(x+i,y+j,r[i]==='#'?k:1-k)})
  }
  function cloud(x,y,k=1,large=false){
   const p=[[3,1,3],[7,2,4],[13,4,5],[18,2,3],[22,0,2]];
   if(large)p.push([13,5,7],[20,4,5],[26,2,4],[31,0,2]);
   for(const [a,b,r] of p)disk(x+a,y-b,r,r-1,k);
   for(const [a,b,r] of p)disk(x+a,y-b,r-1,r-2,1-k);
   box(x-1,y,large?36:27,5,1-k);box(x-1,y,large?35:26,1,k);
   box(x+5,y+2,large?12:6,1,k);box(x-4,y+2,4,1,k)
  }
  function spruce(x,y,h,k=1){
   box(x-1,y-h,2,h,k);
   for(let j=0;j<3;j++){
    const ht=round(h*(.33+j*.04)),a=y-h+round(j*h*.24);
    for(let v=0;v<ht;v++){
     const span=Math.floor(v*.54);
     box(x-span,a+v,span*2+1,1,k);
     if(j&&v%3===0)dot(x-span+1,a+v,1-k)
    }
   }
  }
  function finish(c,x,y,w,h,invertUntil=0){
   for(let i=0;i<data.length;i++){
    const v=(data[i]^(i<invertUntil*W))?0:255,p=i*4;
    m.data[p]=m.data[p+1]=m.data[p+2]=v;m.data[p+3]=255
   }
   g.putImageData(m,0,0);c.save();c.imageSmoothingEnabled=false;c.drawImage(can,x,y,w,h);c.restore()
  }
  return {box,dot,pen,disk,star,sprite,cloud,spruce,finish}
 }
 const runners=[[
  '.........###......',
  '.........#o#......',
  '..........#.......',
  '.....#########....',
  '....#ooooooooo#...',
  '...#oo##########..',
  '...#o##ooo##ooo#..',
  '..####oo#oo##o##..',
  '..#oo#oo#oo##o##..',
  '..####ooooo#ooo#..',
  '.##oo##########...',
  '##o##ooooo###.....',
  '..###o#####o####..',
  '....###ooo###oo#..',
  '....#oo#####o##...',
  '...#oo#....##o##..',
  '...####....#####..'
 ],[
  '.....##.....##....',
  '.....#o#...#o#....',
  '.....#########....',
  '....#ooooooooo#...',
  '...#oo#ooooo#oo#..',
  '...#o##ooooo##o#..',
  '...#ooooo#ooooo#..',
  '....##ooooooo##...',
  '..##..########....',
  '.#oo###oooo#o####.',
  '.#o###o#####o#oo#.',
  '..###oo#ooo#####..',
  '.....########.....',
  '....#oo#...#oo#...',
  '....####...####...'
 ]];
 const trophies=[
  '##..#..##',
  '#o#o#o#o#',
  '.#ooooo#.',
  '.#######.'
 ];
 const winnerCat=[
  '.....##..........##.....',
  '.....#o#........#o#.....',
  '.....#oo########oo#.....',
  '....#oooooooooooooo#....',
  '....#oooooooooooooo#....',
  '...#oooo##oooo##oooo#...',
  '...#ooo#oo#oo#oo#ooo#...',
  '...#oooooooooooooooo#...',
  '...#ooooooo##ooooooo#...',
  '....#ooooo#oo#ooooo#....',
  '.##..#oooooooooooo#..##.',
  '#oo#..############..#oo#',
  '#ooo##oooooooooooo##ooo#',
  '.##ooo#ooo#oo#ooo#ooo##.',
  '...##o#oo######oo#o##...',
  '.....##ooo####ooo##.....',
  '......#oooo##oooo#......',
  '......#oooooooooo#......',
  '......############......',
  '......#ooo#..#ooo#......',
  '.....#oooo#..#oooo#.....',
  '.....######..######.....'
 ];
 function course(c,x,y,width,height,idx,report,mode){
  const H=52,W=clip(round(width*H/height),151,590),u=world(W,H);
  const {box,dot,disk,pen,star,spruce,cloud,sprite}=u;
  const floor=H-10,night=idx===1,sky=night?1:0,ink=1-sky;
  const left=12,right=W-38,span=right-left,progress=report.pct/100;
  const px=round(left+span*progress),flagX=W-17;
  box(0,0,W,H,sky);
  if(!night){
   const sun=round(W*.69);
   disk(sun,15,9);disk(sun,15,7,7,0);
   for(let j=0;j<12;j++){
    const a=j*Math.PI/6;
    pen(sun+11*Math.cos(a),15+11*Math.sin(a),sun+13*Math.cos(a),15+13*Math.sin(a))
   }
   cloud(round(W*.09),15,1,W>200);cloud(round(W*.44),11);
   if(W>240&&progress<.92)cloud(W-60,16,1,false);
   for(let j=0;j<3;j++){
    let a=round(W*.34+j*5),b=7+Math.abs(j-1)*3;
    dot(a-1,b);dot(a,b+1);dot(a+1,b)
   }
   // Sawtooth snow peaks, scree hatching, pine silhouettes.
   for(let i=-1;i<=Math.ceil(W/42);i++){
    const mid=i*42+14;
    const h=13+((i+1)*7)%17;
    if(mid+h>W-48)break;
    for(let xx=-h;xx<=h;xx++){
     const top=floor-h+Math.abs(xx);
     box(mid+xx,top,1,floor-top+1,0);dot(mid+xx,top);
     if(xx>=0&&xx<=h&&xx%3===0)pen(mid+xx,top+1,mid+xx-4,top+8);
     if(Math.abs(xx)<h*.29&&xx%6!==1)dot(mid+xx,top+3+(Math.abs(xx)%3));
     if(xx>6&&xx<h&&xx%2===0)dot(mid+xx,top+2)
    }
   }
   for(let i=0;i*53+18<W-50;i++){
    const mid=i*53+7,v=11+((i+7)*13)%16;
    spruce(mid,floor,11+v%11);
    spruce(mid+7,floor,7+v%6);
    if(i%2===0)spruce(mid-6,floor,7+v%5)
   }
  }else{
   for(let i=0;i<35;i++){
    const xx=(i*53+13)%W,yy=3+(i*23)%18;
    if(i%5===0)star(xx,yy,0,2);else dot(xx,yy,0)
   }
   const mx=round(W*.34);
   disk(mx,12,8,8,0);disk(mx+4,9,7,7,1);
   // An industrial district at night, with rooftop vents and lit window rows.
   for(let xx=0,i=0;xx<W-70;i++){
    const cw=9+(i*29)%10,roof=18+(i*17+3)%14;
    box(xx,roof,cw,floor-roof,0);
    if(i%3===0){box(xx+3,roof-5,2,5,0);box(xx+6,roof-2,cw-9,2,0)}
    if(i%5===1){box(xx+3,roof-3,cw-5,3,0);box(xx+5,roof-7,1,4,0);dot(xx+5,roof-9,0)}
    for(let j=1;j<cw-1;j+=3)for(let k=roof+2;k<floor;k+=4)
     if((j+k+i)%5!==0)box(xx+j,k,2,2,1);
    xx+=cw+1
   }
   for(let xx=0,i=0;xx<W-74;i++,xx+=23){
    const roof=floor-7-(i*13)%6;
    box(xx,roof,23,floor-roof+1,0);
    for(let j=0;j<4;j++){pen(xx+6*j,roof,xx+6*j+5,roof-4,0);box(xx+6*j+5,roof-4,1,4,0)}
    box(xx,roof+2,23,5);for(let j=2;j<=20;j+=5)box(xx+j,roof+3,2,2,0)
   }
  }
  // The surface is a continuous meter. Diamonds light as the runner passes them.
  box(0,floor-1,W,H-floor+1,0);box(0,floor,W,2,1);
  box(left,floor+3,hi(0,px-left),5,1);
  for(let i=left;i<px-3;i+=8){box(i,floor+3,1,2,0);box(i+4,floor+6,1,2,0)}
  for(let i=px+4;i<right-1;i+=6)pen(i,floor+3,i-4,floor+7);
  box(0,H-1,W,1);
  for(let i=1;i<4;i++){
   const xx=round(left+span*i/4),hit=progress>=i/4;
   for(let j=-5;j<=5;j++){
    const half=5-Math.abs(j);
    box(xx-half-1,floor+j,half*2+3,1,0);
    box(xx-half,floor+j,half*2+1,1);
    if(!hit&&half>1)box(xx-half+2,floor+j,half*2-3,1,0)
   }
  }
  // Reserve a clear finish line for the player, trophy and pennant.
  if(night||progress>=.92)box(W-52,0,52,floor-1,sky);
  // Finish pennant. A completed job earns its crown.
  box(flagX-2,floor-32,6,31,sky);box(flagX-1,floor-31,17,15,sky);box(flagX,floor-31,2,30,ink);
  box(flagX-1,floor-34,4,3,ink);
  box(flagX+2,floor-29,12,10,ink);
  for(let yy=0;yy<2;yy++)for(let xx=0;xx<3;xx++)if((xx+yy)%2)box(flagX+3+3*xx,floor-27+yy*3,3,3,sky);
  const bot=idx&&progress>=1?winnerCat:runners[idx],base=floor-2,by=base-bot.length;
  const bx=px-Math.floor(bot[0].length/2);
  bot.forEach((line,j)=>{for(let a=0;a<line.length;a++)if(line[a]!=='.')box(bx+a-3,by+j-3,7,7,sky)});
  sprite(bot,bx,by,ink);
  if(progress>=1){
   box(px-6,by-8,13,7,sky);sprite(trophies,px-4,by-7,ink);
   star(px-12,by-4,ink);star(px+11,by-6,ink);
   dot(px-14,by+4,ink);dot(px+6,by-9,ink);
  }else{
   const begin=px-13;
   for(let i=0;i<3;i++){
    const len=5+i*2,cy=base-3-4*i;
    box(begin-len-2,cy-1,len+3,3,sky);box(begin-len,cy,len,1,ink)
   }
  }
  u.finish(c,x,y,width,height,night&&mode==='night'?floor-1:0)
 }
 // Header and progress are separate, so data remains legible throughout the route.
 function run(c,w,h,t,s,d,dt){
  c.save();
  const pad=lo(13,w*.04,h*.035),title=t.title?lo(h*.135,49):0;
  const v=s.scale?s.scale/100:1,detail=s.detailZoom||1;
  const inner=w-2*pad,row=(h-title-2*pad)/2;
  if(t.title)words(c,s,t.title,w/2,pad+title*.39,inner,title*.64,{label:true,zoom:s.labelZoom||1});
  for(let i=0;i<2;i++){
   const info=printReport(d,i+1),name=i?'Printer 2':'Printer 1',y=pad+title+i*row;
   const eta=info.minutes?clockAt(dt,info.minutes):'Done';
   const playable=(inner>=280&&row>=77)||(inner>=510&&row>=49),wide=playable&&inner/row>=6.5,portrait=inner/row<1.8;
   if(inner<280&&row>=103){
    const size=lo(inner*.43,row*.5);
    const avatar=world(20,20);
    avatar.sprite(runners[i],1,i?3:2);avatar.finish(c,pad,y+row*.28-size/2,size,size);
    words(c,s,info.pct+'%',pad+inner,y+row*.28,inner-size,lo(row*.28,inner*.25),{align:'r',zoom:v});
    words(c,s,name,w/2,y+row*.63,inner*.92,lo(row*.18,inner*.135),{label:true,zoom:s.labelZoom||1});
    words(c,s,info.minutes?'Finish '+eta:'Complete',w/2,y+row*.84,inner*.9,lo(row*.14,inner*.125),{bitmap:false,bold:false});
    if(i===0){c.fillStyle=B;c.fillRect(pad,round(y+row-2),inner,1)}
    continue
   }
   const hw=wide?hi(inner*.44,270):inner;
   const hh=playable?(wide?lo(69,row*.58):lo(row*.31,hi(48,inner*.082))):lo(50,row*.55);
   const nameWidth=hw>=475?.31:hw>=270?.40:.53;
   const mid=y+(wide?row/2:hh/2);
   const large=hw>=470&&hh>44;
   const iconW=hw>=545?lo(hw*.064,hh*.82):0;
   if(iconW){
    const avatar=world(20,20);
    avatar.sprite(runners[i],1,i?3:2);avatar.finish(c,pad,mid-iconW*.5,iconW,iconW)
   }
   words(c,s,name,pad+iconW+(iconW?7:0),mid,hw*nameWidth-iconW-(iconW?7:0),lo(hh*.58,hw*.058),{align:'l',label:true,zoom:s.labelZoom||1});
   words(c,s,info.pct+'%',pad+hw-2,mid,hw*(hw<270?.37:.20),lo(hh*.78,hw*.081),{align:'r',zoom:v});
   const fields=[['Layer',info.layer+'/'+info.layers],['Bed',info.bed+'°C'],['Finish',eta]];
   const show=large&&hw>615?[0,1,2]:large?[0,2]:[2];
   if(playable){
    let start=hw*(nameWidth+.028),last=hw*.79;
    const unit=(last-start)/show.length;
    show.forEach((n,j)=>{
     const center=pad+start+unit*(j+.5);
     words(c,s,fields[n][0],center,mid-hh*.20,unit*.92,hh*.23,{label:true,bold:false,zoom:detail});
     words(c,s,fields[n][1],center,mid+hh*.17,unit*.91,hh*.39,{bitmap:false,zoom:v})
    })
   }
   if(playable){
    const cy=wide?y+4:y+hh+2,area=wide?row-9:row-hh-8;
    course(c,wide?pad+hw+11:pad,cy,wide?inner-hw-11:inner,area,i,info,s.mode)
   }else{
    const py=y+hh+(row-hh)*.27;
    const extra=inner>320?' LAYER '+info.layer+'/'+info.layers+'   ·   ':'';
    const txt=extra+(info.minutes?'Finish '+eta:'Complete');
    words(c,s,txt,pad,py,inner*.67,lo(23,(row-hh)*.53),{align:'l',bitmap:false,bold:false});
    const bx=pad+inner*.70,bw=inner*.30;
    c.fillStyle=B;c.fillRect(bx,round(py-4),bw,9);c.fillStyle=P;c.fillRect(bx+2,round(py-2),bw-4,5);
    c.fillStyle=B;c.fillRect(bx,round(py-4),bw*info.pct/100,9);
   }
   if(i===0&&!playable){c.fillStyle=B;c.fillRect(pad,round(y+row-2),inner,1)}
  }
  c.restore()
 }
 // Village follows.
 function scene(c,x,y,w,h,d,dt,s){
  const W=264,H=106,{box,dot,disk,pen,sprite,spruce,cloud,star,finish}=world(W,H);
  const now=dt.getHours()*60+dt.getMinutes(),rise=d.sunrise??480,set=d.sunset??1080;
  const span=(set-rise+1440)%1440||600,phase=(now-rise+1440)%1440,day=phase<span;
  const fraction=day?phase/span:(phase-span)/(1440-span);
  const wet=Number(d.rain)>=70,sky=day||s.mode==='night'?0:1,i=1-sky,floor=H-12;
  const moist=clip(d.indoorRH/100,0,1),heat=v=>clip((v-10)/21,0,1);
  const snow=d.outside<=0,leaf=snow?0:clip((d.outside+6)/25,0,1);
  box(0,0,W,H,sky);
  const cx=round(83+161*fraction),cy=round(28-14*Math.sin(Math.PI*fraction));
  // Sun or crescent moves from the glasshouse to the workshop as time passes.
  if(day){
   if(!wet){cloud(66,19,1,false);cloud(123,13,1,false);cloud(213,22,1,true)}
   disk(cx,cy,14,14,0);disk(cx,cy,8);disk(cx,cy,6,6,0);
   for(let a=0;a<12;a++){
    const dx=Math.cos(Math.PI*a/6),dy=Math.sin(Math.PI*a/6);
    pen(cx+11*dx,cy+11*dy,cx+13*dx,cy+13*dy)
   }
   for(let a=0;a<(wet?0:4);a++){
    const xx=168+a*8,yy=7+Math.abs(a-2)*2;
    if(Math.abs(cx-xx)>16){box(xx-2,yy,2,1);box(xx+1,yy,2,1);dot(xx,yy+1)}
   }
  }else{
   for(let n=0;n<(wet?12:86);n++){
    const xx=(n*97)%264,yy=3+((n*13)%50);
    if(Math.abs(cx-xx)<14&&Math.abs(cy-yy)<14)continue;
    if(n%6===0)star(xx,yy,i,n%12?1:2);else dot(xx,yy,i)
   }
   disk(cx,cy,9,9,i);disk(cx+4,cy-3,8,8,sky);star(cx+5,cy-1,i,2)
  }
  if(wet){
   for(const [xx,yy] of [[69,16],[112,10],[208,15]]){
    const sy=Math.abs(cx-xx-15)<22?hi(yy,cy+7):yy;
    cloud(xx,sy,i,true);
    for(let j=0;j<5;j++){
     const a=xx+4+j*6,b=sy+4+((j+1)%2)*3;
     if(!snow)pen(a,b,a-2,b+3,i);else star(a,b,i,1)
    }
   }
  }
  // Distant snowy ridges.
  for(let n=-1;n<8;n++){
   const mid=n*42+6,r=round(20+8*Math.cos(n*4));
   for(let k=-r;k<=r;k++){
    const X=mid+k,Y=64-r+Math.abs(k);
    box(X,Y,1,98-Y,i);box(X,Y+1,1,98-Y,sky);
    if(k>0&&k%3===0)pen(X,Y+2,X-8,Y+19,i);
    if(Math.abs(k)<8)dot(X,Y+3+Math.abs(k%5),i)
   }
  }
  for(let j=0;j<22;j++){
   const xx=round(j*13)-5;
   if(!day)disk(xx,74,9,16,0);
   spruce(xx,82,18+j*11%20)
  }
  // A small hill and a picket fence.
  box(0,78,W,40,0);box(0,89,W,2);
  for(let a=0;a<264;a+=7){
   const yy=79+round(Math.sin(a/5));
   box(a,yy,5,14);box(a+1,yy-1,3,1);box(a+1,yy+1,2,11,0)
  }
  box(0,83,W,2);
  function flower(xx,base,hh,shape=0){
   box(xx,base-hh,1,hh);
   box(xx-3,base-4,2,2);dot(xx-1,base-2);
   box(xx+2,base-6,2,2);dot(xx+1,base-4);
   const yy=base-hh;
   if(shape===0){disk(xx,yy,3);box(xx-1,yy-1,3,3,0);dot(xx,yy)}
   else if(shape===1){box(xx-2,yy-2,5,4);dot(xx-1,yy-2,0);dot(xx+1,yy-2,0);dot(xx,yy,0)}
   else{disk(xx,yy,2,3);dot(xx,yy-1,0)}
  }
  function tree(xx,base){
   // A nesting box remains visible even in winter.
   for(let j=0;j<46;j++){
    const off=round(2*Math.sin(j*.12)),th=j<4?7-j:4;
    box(xx-th+off,base-j,th*2,1);box(xx-th+off+2,base-j,1,1,0)
   }
   const limbs=[[-18,-48],[-10,-56],[6,-59],[14,-50],[21,-43],[-20,-34],[0,-43]];
   limbs.forEach(([dx,dy],n)=>{
    const X=xx+dx,Y=base+dy;
    pen(xx,base-22,X,Y+2,1,3);
    const size=7+Math.floor(leaf*6)+(n%3);
    disk(X,Y,size);disk(X-1,Y-2,size-2,size-3,0);
    for(let j=0;j<18;j++){
     const a=X+((j*11+n*13)%size)-size*.55,b=Y+((j*7+n)%size)-size*.56;
     if(j<4||j<leaf*17){box(a,b,2,1);box(a+1,b+1,2,1)}
    }
    if(snow){box(X-size+2,Y-size+3,size*2-5,3,0);box(X-size+6,Y-size,size-5,3,0)}
    else{disk(X+1,Y+2,2);dot(X,Y+1,0);dot(X+2,Y-1)}
   });
   const yy=base-32;
   box(xx-7,yy,14,13);box(xx-6,yy+1,11,10,0);
   for(let n=0;n<8;n++)box(xx-1-n,yy-6+n,3+n*2,1);
   disk(xx,yy+5,2);box(xx-2,yy+9,5,1)
  }
  tree(32,93);
  // The propagation house has outlined glass panes and humidity-dependent climbing vines.
  const gL=62,gR=133,gY=53;
  box(gL,gY,gR-gL+1,41);box(gL+2,gY+2,gR-gL-3,37,0);
  for(let j=0;j<37;j++){
   const yy=gY-j*.58;
   box(gL+j,yy,73-j*2,2);
   if(j<34)box(gL+j+2,yy+2,69-j*2,3,0)
  }
  for(let k=0;k<6;k++){
   const xx=gL+k*14;
   pen(xx,gY,98,32,1,2);box(xx,gY+1,2,37);
   if(k<5){
    pen(xx+4,gY+10,xx+9,gY+4);
    pen(xx+8,gY+9,xx+10,gY+6);
    const base=88,sprout=11+round(heat(d.living)*10+moist*(k%2?11:7));
    box(xx+7,base-sprout,1,sprout);
    for(let j=0;j<sprout-4;j+=4){
     const side=(j/4)%2?1:-1,by=base-sprout+j;
     disk(xx+7+side*2,by,2,1);box(xx+7+side*3,by-2,2,2)
    }
   }
  }
  box(gL-2,gY,76,3);box(gL,74,74,1);box(gL,87,74,7);box(gL+1,89,72,1,0);
  for(let n=0;n<5;n++)box(gL+n*14+5,90,1,4,0);
  box(95,28,6,5);box(93,27,10,2);
  for(let k=0;k<3;k++){box(96+k*2,29,1,3,0)}
  function flue(xx,yy,heatLevel){
   box(xx-4,yy+1,8,30);box(xx-3,yy+2,4,26,0);
   box(xx-6,yy-1,12,4);box(xx-4,yy,8,1,0);
   for(let j=0;j<5;j++)box(xx-3,yy+5+5*j,3,1);
   const count=round((1-heatLevel)*4)+1;
   for(let j=0;j<count;j++){
    const a=xx+round(3*Math.sin(j*1.6)),b=yy-4-j*4;
    box(a-1,b,3,2,i);dot(a+2,b+1,i)
   }
  }
  function window(xx,yy,v){
   box(xx-1,yy,14,16);box(xx+1,yy+2,10,12,0);
   box(xx+5,yy+1,2,13);box(xx,yy+7,12,1);
   box(xx-2,yy+16,16,2);box(xx,yy+16,12,1,0);
   if(v<19){pen(xx+2,yy+12,xx+4,yy+9);pen(xx+7,yy+5,xx+9,yy+3)}
   if(v>23){box(xx-3,yy+1,2,12);box(xx+13,yy+1,2,12)}
  }
  // Workshop with a turbine window and three bands of steel cladding.
  box(190,61,63,33);box(192,63,59,29,0);
  for(let yy=63;yy<92;yy+=4)box(192,yy,58,1);
  box(204,65,30,29);box(206,67,26,24,0);
  for(let a=0;a<5;a++)box(206,69+4*a,26,2);
  box(235,65,15,27,0);window(237,66,d.workshop);
  flue(239,31,heat(d.workshop));
  for(let j=0;j<23;j++){
   const left=188+round(j*.6),right=255-round(j*.6);
   box(left,61-j,right-left,1);
   if(j%4===2)box(left+3,61-j,right-left-6,1,0);
   if(j%4<2)for(let a=left+7;a<right-6;a+=10)dot(a,61-j,0)
  }
  box(216,50,14,10);
  disk(223,50,6);disk(223,50,4,4,0);
  const rotor=Math.PI*heat(d.workshop)*.45;
  for(let j=0;j<4;j++)pen(223,50,223+round(Math.cos(rotor+j*Math.PI*.5)*4),50+round(Math.sin(rotor+j*Math.PI*.5)*4));
  // Gabled cottage. The bedroom heat changes the steam and window shutters.
  const home=161;
  flue(183,23,heat(d.bedroom));
  box(128,55,68,39);box(130,57,63,34,0);
  for(let yy=61;yy<92;yy+=5)box(130,yy,62,1);
  for(let j=0;j<39;j++){
   const yy=22+j,edge=round(j*1.08);
   box(home-edge-1,yy,edge*2+3,1);
   if(j>4)box(home-edge+4,yy,edge*2-8,1,0);
   if(j%4===2){box(home-edge+1,yy,3,1,0);box(home+edge-3,yy,3,1,0)}
   if(j>12&&j%4===0)box(home-edge+7,yy,edge*2-14,1)
  }
  box(143,42,36,17,0);
  disk(home,48,11);disk(home,48,9,9,0);disk(home,48,7);disk(home,48,6,6,0);
  box(home-1,41,3,14);box(home-7,47,15,2);
  box(134,62,54,29,0);window(136,65,d.bedroom);window(177,65,d.bedroom);
  box(home-9,68,19,25);disk(home,68,9,6);box(home-7,68,15,22,0);
  disk(home,68,7,4,0);
  for(let k=0;k<4;k++)box(home-6+k*4,68,2,22);
  box(home-6,68,13,7);box(home-4,69,9,4,0);box(home,69,1,4);box(home-4,71,9,1);
  box(home+1,79,5,5);box(home+2,80,2,2,0);box(home-11,91,23,2);
  // Garden beds and path.
  box(0,floor,W,H-floor);box(0,floor+2,W,2,0);
  for(let xx=0;xx<W;xx+=4){box(xx,97,1,2);dot(xx+2,101,0);dot(xx,104,0)}
  for(let n=0;n<13;n++){
   const yy=floor+n,ox=home+round(Math.sin(n*.27)*3);
   box(ox-11-n,yy,22+n*2,1,0);
   if(n%4===1)box(ox-10-n,yy,20+n*2,1);
   dot(ox-5+n%11,yy)
  }
  for(let xx=3;xx<W;xx+=6){
   if(xx>146&&xx<177)continue;
   const v=[d.outside,d.living,d.bedroom,d.workshop][Math.floor(xx/66)];
   const k=round((xx%5+2)*moist+heat(v)*5);
   if(v>2&&k>3){flower(xx,95,5+k,(xx%7)%3)}
   else{pen(xx-2,92,xx,94);pen(xx+3,91,xx+1,94)}
  }
  if(snow)for(let xx=0;xx<W;xx+=9)if(xx<123||xx>204)box(xx,92,9,3,0);
  const rabbit=['..##..##....','..#o#.#o#...','..#o###o#...','..#ooooo##..','.#oo#ooooo#.','.#ooooooo###','..##ooooo#o#','...#ooooo##.','..######o#..','.......###..'];
  sprite(rabbit,45,84);
  // Clear an inset for the humidity reading.
  box(0,0,64,23,sky);box(3,3,59,18,0);box(4,2,57,20,0);
  box(5,3,55,18);box(4,4,57,16);
  for(let b=0;b<7;b++)box(13-Math.floor(b*.63),6+b,1+2*Math.floor(b*.63),1,0);
  disk(13,13,4,4,0);
  const a=round(moist*7);
  if(a)box(11,16-a,5,a,1);
  finish(c,x,y,w,h);
  words(c,s,'RH '+round(d.indoorRH)+'%',x+w*40/264,y+h*12/106,w*37/264,h*10/106,{bold:false,ink:P})
 }
 function garden(c,w,h,t,s,d,dt){
  const pad=lo(11,w*.04,h*.04),inner=w-2*pad,ih=h-2*pad,scale=s.scale?s.scale/100:1;
  const top=t.title?lo(ih*.13,44):0;
  c.save();
  if(top)words(c,s,t.title,w/2,pad+top*.39,inner,top*.6,{label:true,zoom:s.labelZoom||1});
  const area=ih-top;
  const boxes=[['Outside',d.outside],['Living room',d.living],['Bedroom',d.bedroom],['Workshop',d.workshop]];
  const wide=inner/area>=3.3,narrow=inner<410||inner/area<1.23;
  let cap=0,start=pad,width=inner,columns=narrow?2:4,drawer=false;
  if(inner>=480&&area>=215&&!wide&&!narrow){
   cap=lo(area*.718,inner*.475);drawer=true;scene(c,pad,pad+top,inner,cap,d,dt,s)
  }else if(inner>=615&&area>=100&&wide){
   const sceneWidth=lo(inner*.53,area*2.64);
   drawer=true;scene(c,pad,pad+top,sceneWidth,area,d,dt,s);start=pad+sceneWidth+11;width=inner-sceneWidth-11;columns=width>550?4:2
  }else if(inner>=315&&area>=280){
   cap=lo(area*.45,inner*.43);drawer=true;scene(c,pad,pad+top,inner,cap,d,dt,s);columns=2
  }
  if(!drawer){
   const y=pad+top+lo(area*.092,24);
   const lit=sunDetails(d,dt).lit;
   const txt=(lit?'Day':'Night')+'   /   RH '+round(d.indoorRH)+'%';
   words(c,s,txt,w/2,y,width*.92,lo(area*.138,32),{label:true,bold:false,bitmap:area>115});
   cap=lo(area*.23,56);c.fillStyle=B;c.fillRect(pad,pad+top+cap-1,width,1)
  }
  if(!drawer&&width<270&&area>275)columns=1;
  const cell=width/columns,rows=4/columns,rh=(area-cap)/rows;
  boxes.forEach(([label,v],i)=>{
   const col=i%columns,row=Math.floor(i/columns),left=start+cell*col,y=pad+top+cap+rh*row;
   c.fillStyle=B;
   if(col)c.fillRect(round(left),round(y+rh*.12),lo(2,hi(1,round(w/650))),round(rh*.78));
   if(row)c.fillRect(round(left+cell*.04),round(y),round(cell*.92),1);
   words(c,s,label,left+cell/2,y+rh*.26,cell*.82,lo(32,rh*.232),{label:true,bitmap:false,zoom:s.labelZoom||1});
   const value=String(num(v)),mid=left+cell/2;
   if(cell>=126&&rh>=77){
    // Set the unit as a superscript. A shared digit size keeps the decimal
    // digits level whether the outdoor reading is 5.4 or -15.4.
    const ht=lo(66,rh*.435,cell*.24)*lo(1.1,scale),unit=ht*.425;
    const n=value.length*6-4,span=n*ht*.9/7,u=unit*10*.9/7;
    const total=span+u+ht*.11,ratio=lo(1,cell*.81/total);
    const offset=mid-total*ratio*.5;
    words(c,s,value,offset,y+rh*.69,span*ratio+1,ht*ratio,{align:'l'});
    words(c,s,'°C',offset+(total-u)*ratio,y+rh*.69-(ht-unit)*ratio*.5,u*ratio+1,unit*ratio,{align:'l',bold:false})
   }else words(c,s,value+'°C',mid,y+rh*.69,cell*.82,lo(60,rh*.46),{zoom:scale,bitmap:cell>=126})
  });
  c.restore()
 }
 return {run,garden,words}
})();
function drawArcadeRun(c,w,h,t,s,d,dt){inkArcade.run(c,w,h,t,s,d,dt)}
function drawPixelGarden(c,w,h,t,s,d,dt){inkArcade.garden(c,w,h,t,s,d,dt)}

// The calendar and summaries read the same inclusive Monday-based interval.
// Date.UTC on local calendar fields keeps day boundaries stable across clock changes.
function sourceStats(d={},dt=new Date()){
 const day=86400000,end=Date.UTC(dt.getFullYear(),dt.getMonth(),dt.getDate()),row=(dt.getDay()+6)%7;
 const start=end-(12*7+row)*day,series=[];
 const hash=i=>{
  let v=Math.imul(i^0x13d18ab7,0x45d9f3b);
  v=Math.imul(v^(v>>>16),0x45d9f3b);
  return ((v^(v>>>16))>>>0)/4294967296
 };
 for(let stamp=start,i=0;stamp<=end;stamp+=day,i++){
  const key=stamp/day,weekend=i%7>=5,intensity=hash(Math.floor((key+3)/7));
  const quiet=hash(key+510)<(weekend?.56:.11)+(intensity<.16?.24:0);
  let count=quiet?0:1+Math.floor(hash(key)*(.48+intensity*.95)*(weekend?5:10));
  if(stamp===end&&Number.isFinite(d.commits))count=Math.max(0,Math.round(d.commits));
  series.push(count)
 }
 const sum=vals=>vals.reduce((n,v)=>n+v,0);
 let streak=0;
 while(streak<series.length&&series[series.length-1-streak]>0)streak++;
 return {total:sum(series),streak,today:series[series.length-1],week:sum(series.slice(84)),start,end,series}
}

// Common ruler, type and glyphs for the three Code Desk panels.
function sourceTools(c,w,h,t,s,d,dt){
 const z=(s.scale||100)/100,detail=s.detailZoom||1,head=s.labelZoom||1;
 const pad=Math.round(Math.min(28,w*.056,h*.146)),right=w-pad,width=w-2*pad;
 const fMain=s.font??3,fLabel=s.label??0,fDetail=s.body??4;
 const rail=(x,y,length,thick=2)=>{c.fillStyle='#000';c.fillRect(Math.round(x),Math.round(y),Math.round(length),thick)};
 const draw=(str,x,y,max,size,role='text',align='l',height=size*.86,weight,ink='black')=>{
  if(!max||max<3||height<5)return;
  const value=role==='value',lab=role==='label',mono=role==='mono';
  const face=value?fMain:lab?fLabel:mono?4:fDetail;
  const fs=size*(value?z:lab?head:detail);
  const caption=lab&&s.caps?String(str).toUpperCase():String(str);
  return typeFit(c,caption,x,y,max,fs,face,weight||(value?s.weight||600:lab?600:500),align,ink,height)
 };
 const glyph=(name,x,y,size)=>{
  c.save();c.translate(x,y-size/2);c.scale(size/32,size/32);
  c.fillStyle=c.strokeStyle='#000';c.lineCap='round';c.lineJoin='round';c.lineWidth=2.9;
  const pen=path=>c.stroke(new Path2D(path));
  const dot=(a,b,r=3.6,ink='white')=>{c.fillStyle=ink;c.beginPath();c.arc(a,b,r,0,2*Math.PI);c.fill();c.stroke()};
  if(name==='branch'){
   pen('M7 6V25M7 20C7 13 25 19 25 6');dot(7,6);dot(7,26);dot(25,6)
  }else if(name==='pr'){
   pen('M6 6V26 M14 7H21Q26 7 26 12V26 M19 2L14 7L19 12');dot(6,6);dot(6,26);dot(26,26)
  }else if(name==='terminal'){
   c.lineWidth=3.5;pen('M3 6L13 16L3 26 M15 25H29')
  }else if(name==='pass'||name==='fail'){
   dot(16,16,13,'black');c.strokeStyle='white';c.lineWidth=3.2;
   pen(name==='pass'?'M8 16L14 22L24 11':'M10 10L22 22M22 10L10 22')
  }else if(name==='watch'){
   dot(16,18,11);pen('M13 2H19M16 13V18L20 20M24 10L27 7')
  }
  c.restore()
 };
 const header=(title,mark,cy,font,available=width)=>{
  const enabled=t.icon!=='none'&&s.icons!=='off'&&s.family!=='none';
  const sz=enabled?Math.min(font*(s.symbolZoom||1),available*.24,cy*1.34):0;
  if(sz){
   if(t.icon&&typeof unifiedMark==='function')unifiedMark(c,t.icon,pad,cy,sz,'black',{family:s.family,d,dt});
   else glyph(mark,pad,cy,sz)
  }
  const off=sz?sz+Math.min(13,available*.04):0;
  draw(t.title||title,pad+off,cy,available-off,font,'label','l',font*.88,700)
 };
 return {pad,right,width,draw,glyph,header,rail}
}

function drawSourceDesk(c,w,h,t={},s={},d={},dt=new Date()){
 c.save();
 const {pad,right,width,draw,header,rail}=sourceTools(c,w,h,t,s,d,dt);
 const stats=sourceStats(d,dt),repo=String(d.repo||'paperboard/dashboard');
 const numDate=ms=>new Date(ms).toLocaleDateString('en-GB',{timeZone:'UTC',day:'numeric',month:'short'});
 const tall=h>=300,wide=w>=565,full=tall&&wide;
 const bar=Math.min(76,Math.round(h*(full?.162:.189)),Math.round(w*.172));
 const headSize=Math.min(36,bar*.52),at=bar*.50;
 const stamp=dt.toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short'});
 const showDate=wide,stampW=showDate?Math.min(315,width*.392):0;
 const label=(t.title||repo);
 header(!wide&&repo.length>18?repo.split('/').pop():label,'branch',at,headSize,width-stampW);
 if(showDate){
  const sz=Math.min(28,bar*.40),clockW=stampW*.36;
  draw(stamp,pad+width-stampW*.94,at,stampW*.54,sz*.90,'text','l',sz*.73,500);
  draw(localHM(dt),right,at,clockW,sz,'mono','r',sz*.85,600)
 }
 rail(pad,bar,width,2);
 const bottomH=Math.min(88,Math.round(h*.176));
 const foot=h-bottomH;
 function drawCell(x,y,W,H,n){
  const X=Math.round(x),Y=Math.round(y),a=Math.max(3,Math.round(W)),b=Math.max(3,Math.round(H));
  const pen=Math.min(a,b)>=18?2:1;
  c.fillStyle='#000';
  if(n===0&&Math.min(a,b)<10){c.fillRect(X+Math.floor(a/2)-1,Y+Math.floor(b/2)-1,2,2);return}
  c.fillRect(X,Y,a,b);
  if(n>=6)return;
  c.fillStyle='#fff';c.fillRect(X+pen,Y+pen,a-pen*2,b-pen*2);
  if(!n)return;
  c.fillStyle='#000';
  if(Math.min(a,b)<13){
   const r=n<=2?.33:.62;
   c.fillRect(X+pen,Y+b-pen-Math.ceil((b-pen*2)*r),a-pen*2,Math.ceil((b-pen*2)*r));return
  }
  if(n<=2){
   const r=Math.floor(Math.min(a,b)*.36);c.fillRect(X+Math.floor((a-r)/2),Y+Math.floor((b-r)/2),r,r)
  }else{
   c.save();c.beginPath();c.rect(X+pen,Y+pen,a-pen*2,b-pen*2);c.clip();
   c.strokeStyle='#000';c.lineCap='butt';c.lineWidth=2.55;c.beginPath();
   for(let i=-b;i<a;i+=6){c.moveTo(X+i,Y+b);c.lineTo(X+i+b,Y)}
   c.stroke();c.restore()
  }
 }
 function matrix(X,Y,W,H,labels){
  const left=labels?Math.min(57,W*.108):0,top=labels?Math.min(36,H*.128):0;
  const bottom=labels?Math.min(40,H*.144):0;
  const sx=(W-left)/13,sy=(H-top-bottom)/7;
  const gx=Math.max(1,Math.round(sx*.185)),gy=Math.max(1,Math.round(sy*.17));
  const x0=X+left,y0=Y+top;
  const sz=Math.min(23,top*.67,sy*.87);
  if(labels){
   for(const [i,cap] of [[0,'Mon'],[2,'Wed'],[4,'Fri'],[6,'Sun']]){
    draw(cap,x0-left*.22,y0+(i+.5)*sy,left*.78,sz,'text','r',sy*.66)
   }
   const first=new Date(stats.start).getUTCMonth()===new Date(stats.start+604800000).getUTCMonth()?0:1;
   let last='',boundary=-1000;
   for(let week=first;week<13;week++){
    const date=new Date(stats.start+week*604800000);
    const month=date.toLocaleDateString('en-US',{timeZone:'UTC',month:'short'});
    const room=sx*1.73,xx=Math.min(x0+week*sx+gx/2,X+W-room-gx/2);
    if(last!==month&&xx>=boundary){
     draw(month,xx,Y+top*.42,room,sz,'text','l',top*.62,600);
     boundary=xx+room+2
    }
    last=month
   }
   const labelsText=['0','1–2','3–5','6+'],levels=[0,1,4,7],cy=Y+H-bottom*.40;
   const side=Math.max(9,Math.round(Math.min(22,bottom*.59)));
   for(let i=0;i<4;i++){
    const xx=x0+sx*13*i/4+gx/2;
    drawCell(xx,cy-side/2,side,side,levels[i]);
    draw(labelsText[i],xx+side+7,cy,3.25*sx-side-10,sz,'text','l',bottom*.68)
   }
  }
  stats.series.forEach((value,i)=>{
   const a=Math.floor(i/7),b=i%7;
   drawCell(x0+a*sx+gx/2,y0+b*sy+gy/2,sx-gx,sy-gy,value)
  })
 }
 function footStats(y,height){
  const values=[stats.today,stats.week,stats.streak];
  const captions=width>480?['Today','This week','Day streak']:['Today','Week','Streak'];
  const block=width/3;
  rail(pad,y,width);
  for(let i=0;i<3;i++){
   const xx=pad+i*block+(i?block*.074:0),limit=block*(i===1?.852:.926);
   if(i)c.fillRect(Math.round(pad+i*block),Math.round(y+height*.25),2,Math.round(height*.5));
   if(width>=480||height<48){
    const fs=Math.min(48,height*.59,block*.224);
    draw(captions[i],xx,y+height*.487,limit*.65,Math.min(fs*.66,block*.163),'label','l',height*.50);
    draw(values[i],xx+limit,y+height*.487,limit*.323,fs,'value','r',height*.60,700)
   }else{
    draw(values[i],xx+limit/2,y+height*.355,limit,Math.min(block*.64,height*.51),'value','c',height*.404,700);
    draw(captions[i],xx+limit/2,y+height*.744,limit,Math.min(24,height*.275),'label','c',height*.25)
   }
  }
 }
 if(full){
  const bY=bar+Math.min(16,h*.032),bH=foot-bar-2*(bY-bar),aW=width*.296;
  const a=pad+aW*.5;
  draw('Commits',a,bY+bH*.091,aW,Math.min(34,bH*.142),'label','c',bH*.138,600);
  draw(stats.total,a,bY+bH*.397,aW,Math.min(157,bH*.60),'value','c',bH*.435,700);
  draw('13 weeks',a,bY+bH*.73,aW,Math.min(33,bH*.136),'label','c',bH*.133,600);
  draw(numDate(stats.start)+' – '+numDate(stats.end),a,bY+bH*.918,aW,Math.min(24,bH*.098),'text','c',bH*.094,500);
  matrix(pad+width*.334,bY,width*.666,bH,true);
  footStats(foot,bottomH)
 }else if(w>=650&&h<=180){
  const body=h-bar;
  draw(stats.total,pad+width*.086,bar+body*.49,width*.165,body*.75,'value','c',body*.6,700);
  draw('Commits',pad+width*.177,bar+body*.33,width*.157,body*.265,'label','l',body*.238);
  draw('13 weeks',pad+width*.177,bar+body*.665,width*.157,body*.227,'text','l',body*.201);
  for(let i=0;i<3;i++){
   const x=pad+width*(.343+i*.219);
   rail(x,bar+body*.22,2,Math.round(body*.56));
   draw(['Today','This week','Day streak'][i],x+width*.108,bar+body*.722,width*.188,body*.216,'label','c',body*.195);
   draw([stats.today,stats.week,stats.streak][i],x+width*.108,bar+body*.337,width*.188,body*.431,'value','c',body*.342,700)
  }
 }else if(w>=320&&h>=180){
  const top=bar+7,height=foot-top-6;
  const lead=width*.342;
  draw(stats.total,pad+lead/2,top+height*.32,lead,Math.min(105,height*.65),'value','c',height*.47,700);
  draw('Commits',pad+lead/2,top+height*.723,lead,Math.min(29,height*.24),'label','c',height*.206);
  draw('13 weeks',pad+lead/2,top+height*.916,lead,Math.min(22,height*.18),'text','c',height*.166);
  matrix(pad+width*.39,top,width*.61,height,width>425&&height>161);
  footStats(foot,bottomH)
 }else if(h>=240){
  const top=bar+3,height=foot-top;
  draw(stats.total,w/2,top+height*.203,width,Math.min(106,height*.388),'value','c',height*.283,700);
  draw('Commits / 13 weeks',w/2,top+height*.462,width,Math.min(23,height*.14),'label','c',height*.147);
  matrix(pad,top+height*.578,width,height*.37,false);
  footStats(foot,bottomH)
 }else{
  const body=h-bar;
  draw(stats.total,pad+width*.23,bar+body*.49,width*.44,Math.min(83,body*.78),'value','c',body*.665,700);
  draw('Commits',pad+width*.52,bar+body*.33,width*.47,Math.min(38,body*.29),'label','l',body*.275);
  draw('13 weeks',pad+width*.52,bar+body*.666,width*.47,Math.min(27,body*.245),'text','l',body*.25)
 }
 c.restore()
}

function drawDevQueue(c,w,h,t={},s={},d={},dt=new Date()){
 c.save();
 const {pad,right,width,draw,glyph,header,rail}=sourceTools(c,w,h,t,s,d,dt);
 const bar=Math.min(76,h*.255,w*.18),normal=w>=330,larger=normal&&h>=240;
 const branch=String(d.branch||'main'),title=t.title|| (normal?'Open work':'Queue');
 const tag=normal?Math.min(165,width*.35):0;
 const font=Math.min(36,bar*.52);
 header(title,'pr',bar*.5,font,width-tag);
 if(tag){
  const sz=Math.min(bar*.39,tag*.20),hasIcon=s.icons!=='off'&&s.family!=='none'&&t.icon!=='none';
  const value=Math.min(27,bar*.39);
  c.save();c.font=styleFont(4,500,value);const textW=Math.min(tag*.70,c.measureText(branch).width+2);c.restore();
  if(hasIcon)glyph('branch',right-textW-sz-6,bar*.5,sz);
  draw(branch,right,bar*.5,textW,value,'mono','r',bar*.43)
 }
 rail(pad,bar,width);
 const base=h-Math.min(82,h*.275);
 const box=base-bar,col=width/3,counts=[d.prs??2,d.reviews??1,d.issues??5];
 const names=width>=375?['Open PRs','Reviews','Issues']:['PRs','Review','Issues'];
 for(let i=0;i<3;i++){
  const cx=pad+(i+.5)*col;
  draw(counts[i],cx,bar+box*.365,col*.90,Math.min(box*.73,99,col*.83),'value','c',box*.54,700);
  draw(names[i],cx,bar+box*.800,col*.94,Math.min(28,box*.264),'label','c',box*.25,600)
 }
 const passed=Boolean(d.buildOK??true),cy=(base+h)*.5;
 const isSmall=w<270,label=passed?(isSmall?'CI passed':'Build passed'):(isSmall?'CI failed':'Build failed');
 const sz=Math.min(34,(h-base)*.45,width*.093);
 c.fillStyle='black';
 for(let k=0;k<width;k+=7)c.fillRect(pad+k,Math.round(base),2,2);
 glyph(passed?'pass':'fail',pad,cy,sz);
 const offset=sz+Math.min(11,sz*.4),stopW=width*.29;
 draw(label,pad+offset,cy,width*.70-offset,Math.min(32,(h-base)*.5),'label','l',(h-base)*.49,700);
 if(larger&&s.icons!=='off'&&s.family!=='none')glyph('watch',right-stopW,cy,sz*.78);
 draw((d.buildMin??4)+(isSmall?'m':' min'),right,cy,stopW*(larger?.76:1),Math.min(28,(h-base)*.45),'mono','r',(h-base)*.427);
 c.restore()
}

function drawDevBudget(c,w,h,t={},s={},d={},dt=new Date()){
 c.save();
 const {pad,right,width,draw,header,rail}=sourceTools(c,w,h,t,s,d,dt);
 const title=t.title||'Codex usage',bar=Math.min(67,h*.317,width*.255);
 header(title,'terminal',bar*.58,Math.min(31,bar*.615),width);
 const narrow=w<335,space=h-bar;
 const values=[d.shortUse??38,d.weeklyUse??62];
 const track=(x,y,length,depth,v)=>{
  const N=Math.max(8,Math.min(28,Math.floor(length/12)));
  const width=length/N;
  const used=length*v/100;
  const top=Math.round(y-depth/2),H=Math.round(depth);
  c.fillStyle='black';
  c.fillRect(Math.round(x),top,Math.round(length),H);
  c.fillStyle='white';
  c.fillRect(Math.round(x)+2,top+2,Math.round(length)-4,H-4);
  c.fillStyle='black';c.fillRect(Math.round(x),top,Math.round(used),H);
  c.fillStyle='white';
  for(let j=1;j<N;j++)if(j*width<used)c.fillRect(Math.round(x+j*width),top+1,2,H-2);
  c.fillStyle='black';
  for(let j=1;j<N;j++)if(j*width>used)c.fillRect(Math.round(x+j*width),top+1,1,H-2);
 };
 for(const [i,raw] of values.entries()){
  const value=Math.round(Math.min(100,Math.max(0,raw))),row=space*.5,top=bar+i*row;
  const label=i?'Weekly':'5-hour',small=narrow||h>280;
  const cy=top+(small?.262:.445)*row;
  const fs=Math.min(31,small?row*.46:row*.63),valueSize=Math.min(45,small?row*.51:row*.68);
  draw(label,pad,cy,width*(small?.546:.226),fs,'label','l',small?row*.40:row*.61,600);
  draw(value+'%',right,cy,width*(small?.42:.213),valueSize,'value','r',small?row*.423:row*.67,700);
  const x=small?pad:pad+width*.272,length=width*(small?1:.49);
  const depth=Math.max(6,Math.min(42,(s.barZoom||1)*row*(small?.219:.432),row*(small?.276:.61)));
  track(x,small?top+row*.727:cy,length,depth,value)
 }
 c.restore()
}

function drawGameReadout(c,w,h,t,s,d,dt){
 const sky=sunDetails(d,dt),r=readValues(d,dt);
 const [title,hero,foot,pattern]={
 'game-clock':['Local time',localHM(dt),'Workshop  '+r.workshop.val,'watch'],
 'game-power':['Grid import',num(d.power,2)+' kW',r.hourCost.val+' / h','bolt'],
 'game-weather':[r.weather.val,localHM(dt),r.rain.val+' rain   '+r.wind.val,'cloud'],
 'game-car':['Enyaq',r.charge.val,r.range.val+' range','heart']
 }[t.kind];
 const bitmap={
 watch:['00011111000','00001110000','00111111100','01100100110','11000100011','10000100001','10000111001','10000000001','11000000011','01100000110','00111111100'],
 bolt:['00000001110','00000011100','00000111000','00001110000','00011111111','00111111110','00000011100','00000111000','00001110000','00011100000','00110000000'],
 cloud:['00001110000','00010001000','00100000100','01100000110','10000000001','10000000001','01111111110','00000000000','01000100010','10001000100','00000000000'],
 heart:['00000000000','01110001110','11111011111','11011111111','11111111111','01111111110','00111111100','00011111000','00001110000','00000100000','00000000000']
 }[pattern],factor=Math.min(w/455,h/240),center=w*.5;
 const text=(...a)=>inkArcade.words(c,s,...a),z=Math.max(2,Math.round(4*factor*s.symbolZoom)),show=s.icons!=='off'&&t.icon!=='none',mid=h*.195;
 c.save();c.fillStyle='#000';
 const tw=show?Math.min(w*.67,String(t.title||title).length*25*factor):w*.87,offset=show?z*7:0;
 if(show){
  const left=Math.round(center-tw/2-offset),top=Math.round(mid-z*5.5);
  if(t.icon)unifiedMark(c,t.icon,left,mid,z*11,'black',{family:s.family,d,dt});
  else bitmap.forEach((row,i)=>[...row].forEach((p,j)=>{if(p==='1')c.fillRect(left+j*z,top+i*z,z,z)}))
 }
 text(t.title||title,center+offset,mid,tw,28*factor,{label:true,bold:false,zoom:s.labelZoom});
 text(hero,center,h*.514,w*.86,76*factor,{zoom:s.scale/100});
 if(pattern==='heart'){
  const blocks=20,W=w*.75;
  for(let n=0;n<blocks;n++){
   const H=Math.min(h*.06,12*s.barZoom),x=(w-W)/2+n*W/blocks;
   c.lineWidth=2;c.strokeRect(x,h*.718,W/blocks-4,H);
   if((n+.5)*5<=d.charge)c.fillRect(x,h*.718,W/blocks-4,H)
  }
 }
 text(foot,center,h*(pattern==='heart'?.89:.841),w*.88,30*factor,{bitmap:false,zoom:s.detailZoom,bold:false});
 c.restore()
}
// A weekly, screen-sized commit histogram made from the same calendar as Code desk.
function drawPipeline(c,w,h,t,s,d,dt){
 const T=folioText(c,s),st=sourceStats(d,dt),days=st.series.slice(-7),A=Math.min(w/795,h/480);
 const pad=w*.045,inside=w-pad*2,cols=inside/7;
 const head=String(t.title||'git log  --since=7d'),total=days.reduce((a,b)=>a+b,0);
 c.save();c.fillStyle=c.strokeStyle='black';c.lineCap='round';c.lineJoin='round';
 let mark=0;
 if(s.icons!=='off'&&t.icon!=='none'){
  mark=A*48*s.symbolZoom;unifiedMark(c,t.icon||'terminal',pad,h*.10,mark*.82,'black',{d,dt,family:s.family})
 }
 T(head,pad+mark,h*.10,inside*.7-mark,34*A,'title','l',h*.11);
 T(localHM(dt),w-pad,h*.10,inside*.23,35*A,'detail','r',h*.10);
 line(c,s.internal,pad,.186*h,w-pad,.186*h,2);
 T(total+' commits',pad,.304*h,inside*.63,70*A,'main','l',h*.157);
 T(st.streak+' day streak',w-pad,.304*h,inside*.34,29*A,'detail','r',h*.088);
 const top=Math.max(...days,1),z=Math.max(1.6,Math.min(4,A*4));
 for(let i=0;i<days.length;i++){
  const x=pad+i*cols,mid=x+cols/2,base=h*.814,val=days[i];
  const stamp=new Date(st.end-(6-i)*86400000),HH=val/top*h*.305*Math.min(1.03,s.barZoom);
  const W=cols*.67;
  c.lineWidth=z;
  if(val){
   if(i===6)c.fillRect(mid-W/2,base-HH,W,HH);
   else{
    c.strokeRect(mid-W/2,base-HH,W,HH);
    c.save();c.beginPath();c.rect(mid-W/2,base-HH,W,HH);c.clip();c.lineWidth=z*.7;
    for(let l=mid-W/2-HH;l<mid+W/2;l+=Math.max(6,13*A)){c.beginPath();c.moveTo(l,base);c.lineTo(l+HH,base-HH);c.stroke()}c.restore()
   }
  }
  T(val,mid,base-HH-h*.047,W,34*A,'main','c',.067*h);
  T(stamp.toLocaleDateString('en-GB',{weekday:'short',timeZone:'UTC'}),mid,h*.91,cols*.90,27*A,i===6?'title':'detail','c',.075*h)
 }
 c.fillRect(pad,h*.814,inside,z);
 c.restore()
}
function drawLedger(c,w,h,t,s,d,dt){
 const config={
  'lights':['At home','lightsOn door luxUp luxDown'],
  'appliances':['Appliances','fridgeGoal freezerGoal washLast deskPrinter'],
  'meter-card':['Energy budget','hourEstimate hourGoal rateRoom todayCost'],
  'plug-bank':['Smart plugs','tvNow serverNow tvToday serverToday'],
  'network':['Network','internet dns ha uptime24'],
  'code':['Development','reviews prs issues build']
 };
 const [title,keys]=config[t.kind],bank=readValues(d,dt),T=folioText(c,s),a=Math.min(w/440,h/480),p=w*.064,body=w-2*p;
 const count=h<176?2:4,row=h*.795/count;
 const glyph=s.icons!=='off'&&t.icon!=='none'?Math.min(38*a*s.symbolZoom,body*.16):0;
 if(glyph)unifiedMark(c,t.icon||D.widgets[t.kind].icon,p,h*.091,glyph,'black',{d,dt,family:s.family});
 T(t.title||title,p+glyph*1.38,h*.091,body-glyph*1.38,40*a,'title','l',h*.10);
 line(c,'solid',p,h*.18,w-p,h*.18,s.stroke);
 keys.split(' ').slice(0,count).forEach((key,i)=>{
  const m=bank[key],y=h*.18+row*i;
  if(i)line(c,s.internal,p,y,w-p,y,Math.min(2,s.stroke));
  if(w/h<1.25){
   T(m.label,p,y+row*.312,body,28*a,'detail','l',row*.30);
   T(m.val,p,y+row*.704,body,45*a,'main','l',row*.435)
  }else{
   T(m.label,p,y+row*.5,body*.46,w*.061,'detail','l',row*.62);
   T(m.val,w-p,y+row*.5,body*.495,w*.075,'main','r',row*.66)
  }
 })
}
function drawBrief(c,w,h,t,s,d,dt){
 const T=folioText(c,s),plan=sampleAgenda(dt),next=plan[0],p=w*.062,b=w-2*p,z=Math.min(w/500,h/360);
 if(t.kind==='next-event'){
  const day=next.day?'Tomorrow':'Today';
  T(t.title||day+'  ·  Next up',p,h*.15,b,36*z,'title','l',h*.127);
  T(next.time,p,h*.427,b,118*z,'main','l',h*.26);
  T(next.title,p,h*.72,b,54*z,'title','l',h*.147);
  T('In '+shortDuration(next.delta),p,h*.892,b,30*z,'detail','l',h*.095)
 }else{
  T(t.title||'Coming up',p,h*.124,b,34*z,'title','l',h*.113);
  for(let i=0;i<4;i++){
   const evt=plan[i+1],y=h*(.31+i*.17),label=(evt.day?'Tmr ':'')+evt.time;
   if(i)line(c,s.internal,p,y-.085*h,w-p,y-.085*h,1.5);
   T(label,p,y,b*.355,29*z,'detail','l',h*.092);
   T(evt.title,w-p,y,b*.60,34*z,'main','r',h*.096)
  }
 }
}

// The sample curve starts at the same rate as the current-price reading.
// Compare integer øre, so the selected interval and mean agree with the labels.
function priceSeries(d,dt){
 const input=Number(d.rate??2.52);
 const rate=Math.round((Number.isFinite(input)?input:2.52)*100);
 const cents=[252,224,197,183,161,142,133,115,94,81,114,136].map(v=>Math.round(rate*v/252));
 const start=+dt-60000*dt.getMinutes()-1000*dt.getSeconds()-dt.getMilliseconds();
 const hours=Array.from({length:13},(_,i)=>new Date(start+3600000*i));
 let best=0;
 for(let i=1;i<cents.length-1;i++){
  if(cents[i]+cents[i+1]<cents[best]+cents[best+1])best=i
 }
 return {cents,hours,best,average:(cents[best]+cents[best+1])/200}
}

function drawPriceArt(c,w,h,t,s,d,dt){
 c.save();
 const {cents,hours,best,average}=priceSeries(d,dt);
 const pad=Math.min(31,Math.round(w*.059)),width=w-pad*2,step=width/12;
 const compact=w<430,small=w<265,short=h<180,stack=compact&&!short;
 const header=Math.round(Math.min(100,w*.29,h*.21+Math.max(0,180-h)*.11));
 const foot=Math.round(h-Math.min(stack?Math.min(w*.5,126):86,h*(stack?.31:.18)));
 const size=Math.min(31,header*.54,w*.097);
 const face=(v,x,y,max,sz,align='c',bold=false,ink='black',main=false)=>{
  const zoom=main?s.scale/100:s.detailZoom;
  typeFit(c,v,x,y,max,Math.round(sz*zoom),main?s.font:s.body,main?s.weight:bold?700:500,align,ink,sz*.91)
 };
 const rule=y=>line(c,s.internal,pad,y,w-pad,y,Math.min(4,s.stroke));
 const unit='kr/kWh';
 const showUnit=!small||short;
 const unitRoom=showUnit?Math.min(width*.31,size*3.18):0;
 titleInk(c,t,['Hourly price',pad,header/2,width-unitRoom-6,size,size*1.1,0,1],s,w,h,'prices',d,dt);
 if(showUnit)face(unit,w-pad,header/2,unitRoom,size*.88,'r');
 if(!short&&h>=230)rule(header);
 const tall=w<330&&h>=300;
 const hour=i=>two(hours[i].getHours());
 const tick=i=>hours[i].getDate()!==hours[i-1].getDate();
 const end=best+2;
 const day=hours[best].toLocaleDateString('en-GB',{weekday:'short'});
 const range=hour(best)+'–'+hour(end);
 const amount=(Math.round((Math.abs(average)+1e-9)*100)*Math.sign(average)/100).toFixed(2);
 const negative=cents[0]<0;
 const peak=Math.max(1,...cents.map(Math.abs));
 const zero=!cents.some(Boolean);
 const highlight=i=>i===best||i===best+1;
 const fill=(x,y,a,b)=>c.fillRect(Math.round(x),Math.round(y),Math.round(x+a)-Math.round(x),Math.round(y+b)-Math.round(y));
 c.fillStyle='black';
 // On portrait tiles put hours down the left, preserving all twelve values.
 if(tall){
  const dy=(foot-header-18)/12,sz=Math.min(dy*.81,width*.11),off=width*.19;
  const barX=pad+off,barW=width*.47;
  cents.forEach((v,i)=>{
   const y=header+9+dy*(i+.5),len=barW*Math.abs(v)/peak;
   const x=negative?barX+barW-len:barX,bh=dy*.62;
   if(i&&tick(i))line(c,'dots',pad,y-dy/2,w-pad,y-dy/2,1);
   if(highlight(i)){
    fill(pad,y-dy*.49,off-5,dy*.98);
    fill(x,y-bh/2,len,bh)
   }else if(len>2){
    fill(x,y-bh/2,len,bh);c.fillStyle='white';
    fill(x+1,y-bh/2+1,len-2,bh-2);c.fillStyle='black'
   }
   face(hour(i),pad+(off-5)/2,y,off-8,sz,'c',true,highlight(i)?'white':'black');
   face(num(v/100,2),w-pad,y,width*.31,sz,'r',highlight(i))
  });
  const axis=barX+(negative?barW:0);
  fill(axis-1,header+9,2,dy*12)
 }else{
  const axisHeight=Math.min(74,Math.max(18,h*.151),step*.62+14);
  const fontH=Math.min(27,axisHeight*.59,Math.max(13,step*.55));
  const priceSize=Math.max(12,Math.min(26,h*.063,step*(negative?.34:.39)));
  const values=step>=24;
  const labelSpace=values?priceSize+Math.min(15,h*.032):0;
  const gap=Math.max(3,h*.024),top=header+gap,bottom=foot-axisHeight;
  const baseline=negative?top:bottom,dy=bottom-top-labelSpace;
  const bw=Math.max(5,Math.round(step*Math.min(.83,.65*s.barZoom)));
  const ax=bottom+axisHeight*.49,bandH=Math.min(axisHeight*.79,fontH*1.59);
  const every=step<23?3:1;
  const bwStroke=step<21?1:2;
  fill(pad,baseline-1,width,2);
  const bandInset=every===1?1:-3;
  fill(pad+step*best+bandInset,ax-bandH/2,step*2-2*bandInset,bandH);
  if(!short&&zero){
   face('All 12 hours at 0.00 '+unit,w/2,top+dy*.45,width*.92,Math.min(35,h*.14),'c',true)
  }
  cents.forEach((v,i)=>{
   const x=pad+step*(i+.5),length=dy*Math.abs(v)/peak;
   const y=negative?baseline:baseline-length;
   if(!zero&&i&&tick(i)&&step>=20){
    const span=step>=40||!values?bottom-top-3:dy*.2;
    line(c,'dots',pad+step*i,negative?top:bottom-span,pad+step*i,negative?top+span:bottom,2)
   }
   if(length>0){
    fill(x-bw/2,y,bw,length);
    if(!highlight(i)&&length>2*bwStroke){
     c.fillStyle='white';fill(x-bw/2+bwStroke,y+bwStroke,bw-2*bwStroke,length-2*bwStroke);c.fillStyle='black'
    }
   }
   if(values)face(num(v/100,2),x,baseline+(negative?1:-1)*(length+labelSpace*.53),step*.94,priceSize,'c',highlight(i));
   if(every===1||i%every===0&&(i<best-1||i>best+2))face(hour(i),x,ax,step*.91,fontH,'c',highlight(i),highlight(i)?'white':'black')
  });
  if(every>1){
   for(const i of [best,best+1])face(hour(i),pad+step*(i+.5),ax,step*.8,fontH,'c',true,'white')
  }
 }
 if(!short&&h>=230)rule(foot);
 const fy=(h+foot)/2,fs=Math.min(31,(h-foot)*.61,w*.054);
 if(stack){
  const a=h-foot;
  face('Lowest 2 hours',w/2,foot+a*.24,width,Math.min(24,a*.32),'c');
  face(small?range:day+' '+range,pad,foot+a*.66,width*.44,Math.min(32,a*.38),'l',true,'black',true);
  face(amount+' '+unit,w-pad,foot+a*.66,width*.52,Math.min(28,a*.38),'r',true)
 }else if(w<340){
  face('Low '+range,pad,fy,width*.56,16,'l',true);
  face(amount,w-pad,fy,width*.41,16,'r',true)
 }else{
  const full=w>=670,when=full?day+' '+hour(best)+':00–'+hour(end)+':00':day+' '+range;
  face(full?'Lowest 2 hours':'Lowest 2h',pad,fy,width*.29,fs,'l');
  face(when,w/2,fy,width*.376,fs*1.09,'c',true,'black',true);
  face(amount+' '+unit,w-pad,fy,width*.29,fs,'r',true)
 }
 c.restore()
}

const FAMILIES=['Barlow','Source Serif 4','Bodoni Moda','Barlow Condensed','IBM Plex Mono','Nunito','Atkinson Hyperlegible'];
const LINES={branch:'Branch',stars:'Stars',none:'None',solid:'Solid',double:'Double',dash:'Dashed',dots:'Dotted',dashdot:'Dash & dot',diamond:'Diamond',ticks:'Ticks',wave:'Wave',slash:'Hatching'};
const BARS={blocks:'Segments',solid:'Continuous',line:'Fine rule',dots:'Dots',capsule:'Capsule',hatch:'Striped'};
const BASE={preset:'studio',font:0,label:0,body:0,weight:600,scale:100,caps:false,headers:'plain',icons:'auto',horizontal:'solid',vertical:'solid',internal:'solid',stroke:2,inset:0,border:'none',progress:'blocks',mode:'paper'};
const THEMES=[
 ['studio','Studio',{},'at-home','Everyday overview','Use the same sans serif for readings and labels. Let size distinguish the important numbers.','Keep the clock tall. Group the vehicle and both printers below the smaller readings so their progress bars line up.'],
 ['grove','Botanical',{font:1,label:0,body:0,weight:600,vertical:'none',horizontal:'branch',internal:'dots',stroke:2,inset:4,progress:'dots'},'grove','A tree for the home','Each branch belongs to a room or the outdoors. Warmer readings grow more leaves.','Give the tree a wide central space with a column on either side. Try a different season in Sample data and watch the canopy change.'],
 ['orbit','Starlight',{font:3,label:4,body:0,weight:700,vertical:'stars',horizontal:'stars',internal:'dots',stroke:2,inset:4,progress:'line',mode:'night',caps:true},'orbit','Charge and progress in orbit','The car and printers move with their progress. The sky over the mountains follows sunrise and sunset.','Give the orbits a wide tile for range, print layers and finish estimates. Try Busy workshop in Sample data.'],
 ['daylight','Ripple',{font:5,label:0,body:0,weight:600,vertical:'solid',horizontal:'wave',stroke:2,inset:5,progress:'line'},'daylight','A clock on the horizon','The sun crosses the lake between the sample sunrise and sunset. A crescent takes over at night.','Give the clock half the screen. Group the outdoor weather above the indoor readings and compare both temperatures.'],
 ['dashboard','Index',{font:3,label:0,body:0,weight:600,headers:'underline',vertical:'double',horizontal:'solid',internal:'dots',inset:4,stroke:2},'dashboard','Sixteen readings','Each device has its own four readings. The bottom strip ties the room temperature and current grid load to the time of day.','Choose Readings on any tile to change the selection. Use Spotlight to give the first reading priority.'],
 ['indoor-climate','Gables',{font:5,label:0,body:5,weight:700,horizontal:'solid',vertical:'none',internal:'solid',stroke:2,inset:2},'indoor-climate','One roof per room','Each temperature belongs to the room beneath it. Furniture silhouettes make the rooms recognizable across a table.','Keep the three rooms at equal height. Use the right column for CO₂ and the comparison with outdoors.'],
 ['code-desk','Source',{font:3,label:0,body:4,weight:600,vertical:'solid',horizontal:'solid',internal:'dots',stroke:2,inset:0},'code-desk','Work in progress','A calendar uses four ink patterns for commit counts. Big figures show the work waiting for review.','Keep the calendar wide and the queue above the two usage limits. Try Busy workshop in Sample data to see a failed build.'],
 ['arcade','Arcade',{font:4,label:4,body:4,weight:600,vertical:'solid',horizontal:'solid',stroke:3,inset:2,progress:'blocks'},'arcade','Play through a print','Job progress moves each character toward its own flag. Block letters match the scale of the landscape.','Use both lanes in one wide panel and place the workshop clock above power on the right. Change the two printer percentages in Sample data.'],
 ['village','Village',{font:5,label:5,body:5,weight:700,vertical:'solid',horizontal:'dash',internal:'dots',stroke:2,inset:1,progress:'blocks'},'village','A neighbourhood in pixels','Room readings line up under a tiny village. The sky changes with the clock and foliage responds to indoor conditions.','Keep the street intact. Try morning and night samples, then drag the preview clock past sunset.'],
 ['pipeline','Blueprint',{font:4,label:4,body:4,weight:600,vertical:'solid',horizontal:'solid',internal:'solid',stroke:2,inset:2,mode:'night'},'pipeline','A week of commits','A solid bar picks out today in a week of hatched bars. Code reviews sit above the network readings.','Use the right side for the build outcome and network. Switch to the light setting to check fine hatching.'],
 ['house-check','Inventory',{font:6,label:0,body:0,weight:600,vertical:'solid',horizontal:'solid',internal:'dots',stroke:2,inset:3},'house-check','A household checklist','Matching rows connect three independent lists of readings. The top labels identify the only icons you need.','Group devices by purpose. Change one tile to a compact group of your own readings in the inspector.'],
 ['meter-watch','Utility',{font:3,label:0,body:0,weight:600,vertical:'solid',horizontal:'solid',internal:'solid',stroke:2,inset:1},'meter-watch','Plan the next load','The marker is your hourly target. Any forecast beyond the marker is hatched. Compare it with the power per plug.','Try Busy workshop to see an overrun, then adjust the hourly target in Sample data.'],
 ['home-lab','Console',{font:3,label:0,body:4,weight:600,vertical:'solid',horizontal:'solid',internal:'dots',stroke:2,inset:0},'home-lab','Network monitor','Pair CPU and memory on each host and keep service response times in one column.','Compare the two hosts first, then inspect the individual connections.'],
 ['ledger','Ledger',{font:3,label:0,body:0,weight:600,vertical:'solid',horizontal:'solid',internal:'none',stroke:2,inset:4},'dashboard','Three devices in detail','One prominent number per device leads into its smaller supporting readings.','Keep the three device columns equal. Change the row at the bottom to your favourite four readings.'],

 ['gazette','Gazette',{font:2,label:1,body:1,weight:700,scale:95,icons:'off',horizontal:'double',vertical:'diamond',internal:'solid',stroke:2,progress:'line',inset:3},'daily-brief','A morning edition','High contrast numerals and serif labels give the date the weight of a masthead. Double rules separate sections.','Put the date across the top, the next event on the left and travel details on the right. Keep longer event titles in wider tiles.'],
 ['platform','Platform',{font:3,label:3,weight:700,caps:true,headers:'tag',icons:'off',horizontal:'solid',vertical:'solid',internal:'solid',stroke:4,progress:'solid',mode:'lead',inset:4,scale:106},'departure','Read it on the way out','Condensed bold type fits large numbers in narrow columns. The black lead tile gives the eye a starting point.','Use the car as the lead illustration. Put charge and range beside it, with the weather in a narrow strip below.'],
 ['linen','Linen',{font:5,label:5,body:5,weight:700,scale:96,horizontal:'none',vertical:'none',internal:'dots',stroke:2,border:'round',progress:'dots',inset:5},'indoor-climate','Room by room','Soft corners and rounded figures give related readings a common shape. The cards do the work of separators.','Place the house drawing next to the temperature readings. Keep air quality in a separate card so its units stay clear.'],
 ['relay','Relay',{font:4,label:4,body:4,weight:600,scale:94,headers:'underline',caps:true,horizontal:'dash',vertical:'dashdot',internal:'dots',stroke:2,border:'corners',inset:6,progress:'hatch'},'home-lab','Systems at a glance','Monospaced digits keep percentages aligned. Fine corner marks separate the systems without enclosing every chart.','Pair the node overview with service response times. Give sparklines the wider tile so a spike remains easy to spot.'],
 ['nord','Nord',{font:6,label:0,body:6,weight:400,scale:94,icons:'off',horizontal:'solid',vertical:'none',internal:'solid',stroke:1,inset:8,progress:'capsule'},'hour-by-hour','A quiet forecast','Open columns give large weather symbols room. A thin rule separates the chart from the heading.','Use one column for current conditions. Stretch the forecast across the remaining width to show the next eight hours.'],
 ['nocturne','Nocturne',{font:1,label:5,body:5,weight:600,icons:'off',mode:'night',vertical:'dots',horizontal:'diamond',internal:'diamond',stroke:2,inset:5,progress:'line'},'after-dark','A bedside clock','White serif numerals on a black field pair well with line art. A single ornament marks the break between readings.','Balance the oversized clock with a quiet illustration. Check the physical panel for contrast before using reverse type throughout the day.'],
 ['workshop','Workshop',{font:6,label:3,body:0,weight:700,headers:'tag',horizontal:'slash',vertical:'ticks',internal:'dash',stroke:3,inset:4,progress:'blocks',caps:true},'print-bench','Progress at a distance','Heavy numbers, label strips and segmented meters make changes easy to read from across the workshop.','Keep both jobs the same width. Align the progress bars and reserve the top strip for the combined status.'],
 ['folio','Folio',{font:1,label:3,body:1,caps:true,icons:'off',weight:600,progress:'line',horizontal:'none',vertical:'none',internal:'double',border:'double',stroke:2,inset:6},'energy-window','A household ledger','A serif value paired with a condensed heading separates the total from its unit. Nested frames keep charts contained.','Place current usage on the left and prices on the right. Give the chart twice the width of the total to avoid crowding the hour labels.'],
 ['terminal','Terminal',{font:4,label:4,body:0,weight:700,mode:'alternate',horizontal:'none',vertical:'none',internal:'dashdot',progress:'capsule',inset:5},'code-desk','Activity and limits','Alternating ink and paper separates activity from capacity. The monospaced counts stand out beside the lighter supporting text.','Use the wider column for repository names and commit messages. Place usage limits in the dark column beside them.']
].map(([id,name,props,example,tag,why,tip])=>({id,name,style:{...BASE,...props,preset:id},example,tag,why,tip}));
const getTheme=id=>THEMES.find(t=>t.id===id)||THEMES[0];
state.appearances=state.appearances||{};
state.favourites=(state.favourites||[]).filter(a=>a&&typeof a.name==='string'&&a.style);
function sheet(key=current){return state.appearances[key]||{base:{...getTheme(key).style},parts:{}}}
function partStyle(sh,i){return {...BASE,...sh.base,...sh.parts?.[i]}}
const styleFont=(n,w,size)=>w+' '+size+'px "'+FAMILIES[n]+'",Barlow,sans-serif';
const readyFonts=Promise.all(FAMILIES.flatMap(n=>[400,600,700].map(w=>document.fonts.load(styleFont(FAMILIES.indexOf(n),w,22),'ÆØÅ 18:05'))));
function line(c,id,x1,y1,x2,y2,stroke=2,colour='black'){
 if(!id||id==='none')return;
 const L=Math.hypot(x2-x1,y2-y1);if(L<4)return;
 c.save();c.translate(x1,y1);c.rotate(Math.atan2(y2-y1,x2-x1));
 c.fillStyle=c.strokeStyle=colour;c.lineWidth=stroke;
 const offset=stroke%2?.5:0;c.translate(0,offset);
 const seg=(x,y,x2,y2)=>{c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.stroke()};
 if(id==='branch'||id==='stars'){
  const m=Math.round(L/2),off=Math.min(42,Math.round(L*.33));
  if(id==='branch'){
   seg(0,0,m-off,0);seg(m+off,0,L,0);
   c.beginPath();c.moveTo(m-off,0);c.bezierCurveTo(m-12,-4,m+12,4,m+off,0);c.stroke();
   for(let i=-2;i<=2;i++){const a=m+i*off*.32,sign=i%2?-1:1,r=Math.min(10,L/8);c.beginPath();c.moveTo(a,0);c.quadraticCurveTo(a-r*.8,r*.65*sign,a-r*1.15,r*sign);c.quadraticCurveTo(a+.8,r*.95*sign,a,0);c.fill()}
  }else{
   c.setLineDash([2,6]);seg(0,0,m-12,0);seg(m+12,0,L,0);c.setLineDash([]);
   for(const n of [-1,0,1]){
    const r=n===0?Math.min(L*.18,8):3;
    c.beginPath();
    for(let j=0;j<8;j++){const q=j%2?r*.27:r;c.lineTo(m+n*Math.min(L*.3,22)+q*Math.cos(j*Math.PI/4),q*Math.sin(j*Math.PI/4))}c.fill()
   }
  }
 }else if(id==='diamond'){
  const r=4+stroke*1.6,m=Math.round(L/2);
  seg(0,0,m-r-5,0);seg(m+r+5,0,L,0);c.beginPath();c.moveTo(m-r,0);c.lineTo(m,-r);c.lineTo(m+r,0);c.lineTo(m,r);c.fill()
 }else if(id==='double'){
  const o=1+Math.ceil(stroke/2);seg(0,-o,L,-o);seg(0,o,L,o)
 }else if(id==='slash'){
  const a=stroke+2;for(let i=a;i<L-a;i+=6+stroke*2)seg(i-a,a,i+a,-a)
 }else if(id==='wave'){
  c.beginPath();c.moveTo(0,0);
  for(let i=0;i<L;i+=2)c.lineTo(i,(2+stroke)*Math.sin(i*Math.PI/12));c.stroke()
 }else{
  if(id==='dots'){c.lineCap='round';c.lineWidth=stroke+1;c.setLineDash([.5,5+stroke*2])}
  if(id==='dash')c.setLineDash([7+stroke*2,6+stroke]);
  if(id==='dashdot')c.setLineDash([14,6,stroke,6]);
  seg(0,0,L,0);
  if(id==='ticks')for(let i=0;i<L;i+=13){let a=i%65===0?5:2;seg(i,-a,i,a)}
 }
 c.restore()
}
function meter(c,[x,mid,w,h,percent,n],s){
 const id=s.progress,amt=Math.max(0,Math.min(1,percent/100)),y=Math.round(mid-h/2);
 c.save();c.fillStyle=c.strokeStyle='#000';c.lineWidth=2;
 if(id==='blocks'||id==='dots'){
  if(id==='dots')n=Math.max(4,Math.min(n,Math.floor(w/14)));
  for(let i=0;i<n;i++){
   let left=x+Math.round(w*i/n),right=x+Math.round(w*(i+1)/n)-3;
   c.beginPath();
   if(id==='dots')c.arc((left+right)/2,mid,Math.max(2,Math.min(h/2,(right-left)/2-1)),0,2*Math.PI);
   else c.rect(left+1,y+1,right-left-2,h-1);
   if(i+.5<=amt*n)c.fill();c.stroke()
  }
 }else if(id==='line'){
  c.fillRect(x,mid-1,w,2);c.fillRect(x,mid-4,Math.round(amt*w),8);
  c.beginPath();c.arc(x+Math.round(amt*w),mid,Math.min(8,h*.47),0,2*Math.PI);c.fill()
 }else{
  const round=id==='capsule',H=Math.max(6,Math.round(h*(round?.63:.80))),Y=Math.round(mid-H/2);
  c.beginPath();c.roundRect(x+1,Y+1,w-2,H-2,round?H/2:0);c.stroke();c.clip();
  c.beginPath();c.rect(x,Y,w*amt,H);c.clip();
  if(id==='hatch'){c.lineWidth=4;for(let l=x-H;l<x+w;l+=8){c.beginPath();c.moveTo(l,Y+H);c.lineTo(l+H,Y);c.stroke()}}
  else c.fillRect(x,Y,w,H)
 }
 c.restore()
}
function typeFit(c,value,x,y,width,size,family,weight,align,ink,maxHeight){
 if(!value||width<3)return;
 c.save();c.textAlign='left';c.fillStyle=ink;
 let f=Math.max(12,Math.floor(size)),m,H,W;
 for(let pass=0;pass<5;pass++){
  c.font=styleFont(family,weight,f);m=c.measureText(value);
  H=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;W=Math.max(m.width,m.actualBoundingBoxLeft+m.actualBoundingBoxRight);
  const fit=Math.min(1,width/Math.max(1,W),maxHeight/Math.max(1,H));
  if(fit>=.996||f<=12||pass===4)break;
  f=Math.max(12,Math.min(f-1,Math.floor(f*fit)))
 }
 const drawn=Math.min(W,width);
 const l=align==='l'?x:align==='r'?x-drawn:x-drawn*.5;
 const tx=Math.round(l+Math.max(0,m.actualBoundingBoxLeft)),ty=Math.round(y+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2);
 if(family===2){c.strokeStyle=ink;c.lineWidth=.85;c.strokeText(value,tx,ty,width)}
 c.fillText(value,tx,ty,width);
 c.restore();return drawn
}
function titleInk(c,t,head,s,W,H,id,d,dt){
 const [title,pad,mid,lim,size,span,reverse,wantsIcon]=head;
 const isForecast=t.kind==='forecast'&&(D.texts[id]||[]).some(v=>v[0]==='Temperature + rain chance');
 const limit=isForecast?Math.min(lim,Math.round((W-pad*2)*.397)):lim;
 const raw=t.title||title;
 const label=s.caps?raw.toLocaleUpperCase('en'):raw;
 const mark=s.icons==='off'?'none':t.icon||(wantsIcon||s.icons==='on'?D.widgets[t.kind].icon:'none');
 const tag=s.headers==='tag'&&!reverse,ink=reverse||tag?'white':'black';
 const spanSize=Math.floor(Math.min(span*s.symbolZoom,mid*1.56,limit*.23))||1;
 let start=pad,room=limit,boxPad=tag?Math.min(8,Math.round(lim*.045)):0;
 const shift=mark!=='none'?spanSize+Math.min(9,Math.floor(limit*.04)):0;
 const sizePx=Math.round(size*s.labelZoom*(s.headers==='tag'?.91:1));
 const maxHeight=Math.min(size*1.02,mid*1.5);
 if(tag){
  c.font=styleFont(s.label,700,sizePx);const width=Math.ceil(Math.min(room,c.measureText(label).width+shift+2*boxPad+2));
  const th=Math.min(mid*1.84,Math.max(spanSize+4,size*1.23));
  c.fillStyle='black';c.fillRect(start,Math.round(mid-th/2),width,Math.round(th));
  room-=boxPad*2;start+=boxPad
 }
 if(mark!=='none')smartInk(c,t,mark,start,mid,spanSize,ink,d,dt,s.family);
 const spanText=typeFit(c,label,start+shift,mid,Math.max(8,room-shift),sizePx,s.label,700,'l',ink,maxHeight);
 if(s.headers==='underline'){
  const bottom=Math.round(mid+Math.min(size*.72,mid*.78));
  line(c,'solid',pad,bottom,pad+Math.min(limit,shift+(spanText||0)),bottom,2,ink)
 }
}
function tileFrame(c,s,w,h){
 if(s.border==='none')return;
 const d=Math.max(2,s.stroke),x=3+d/2,y=x,W=w-2*x,H=h-2*x;
 c.save();c.lineWidth=d;c.strokeStyle='black';
 if(s.border==='corners'){
  const side=Math.min(22,H*.17,W*.12);
  for(const i of [0,1])for(const j of [0,1]){
   const a=x+i*W,b=y+j*H;
   c.beginPath();c.moveTo(a+side*(i?-1:1),b);c.lineTo(a,b);c.lineTo(a,b+side*(j?-1:1));c.stroke()
  }
 }else{
  c.beginPath();c.roundRect(x,y,W,H,s.border==='round'?Math.min(24,H*.14):0);c.stroke();
  if(s.border==='double'){c.lineWidth=1;c.strokeRect(x+5,y+5,W-10,H-10)}
 }
 c.restore()
}
const darkTile=(s,i)=>s.mode==='night'||(s.mode==='lead'&&i===0)||(s.mode==='alternate'&&i%2===1);
function seams(c,list,sh){
 // Join adjoining edges belonging to the same tile so an offset grid never makes stray short rules.
 for(const [i,t] of list.entries())for(const axis of ['horizontal','vertical']){
  const a=partStyle(sh,i),vert=axis==='vertical',runs=[];
  for(const [j,u] of list.entries()){
   if(vert?t.x!==u.x+u.w:t.y!==u.y+u.h)continue;
   const start=vert?Math.max(t.y,u.y)*60:xpx(Math.max(t.x,u.x));
   const end=vert?Math.min(t.y+t.h,u.y+u.h)*60:xpx(Math.min(t.x+t.w,u.x+u.w));
   if(end<=start)continue;
   const b=partStyle(sh,j);
   if(darkTile(a,i)!==darkTile(b,j))continue;
   const style=sh.parts?.[i]?a:b;
   runs.push({start,end,stroke:style.stroke,id:style[axis]})
  }
  runs.sort((u,v)=>u.start-v.start);
  const edges=[];
  for(const next of runs){
   const last=edges.at(-1);
   if(last&&next.start===last.end&&next.id===last.id&&next.stroke===last.stroke)last.end=next.end;
   else edges.push(next)
  }
  for(const r of edges){
   const ink=darkTile(a,i)?'white':'black',x=xpx(t.x),y=t.y*60;
   if(vert)line(c,r.id,x,r.start+12,x,r.end-12,r.stroke,ink);
   else line(c,r.id,r.start+12,y,r.end-12,y,r.stroke,ink)
  }
 }
}
// One horizontal unit represents the same quantity on every row of a panel.
function labPanel(c,w,h,t,s,d,dt,title,icon,isNetwork){
 const {pad,right,width,draw,rail}=sourceTools(c,w,h,t,s,d,dt);
 const m=readValues(d,dt),bar=Math.min(76,h*.18,w*.21);
 const val=(key,unit='')=>{
  const raw=key==='internet'?d.wan??d.internet:d[key];
  const text=String(raw===undefined?m[key]?.val??'—':typeof raw==='number'?raw+unit:raw);
  return /^(?:null|undefined|unknown|unavailable|NaN)/i.test(text)?'—':text
 };
 const mark=t.icon||icon,show=s.icons!=='off'&&s.family!=='none'&&mark!=='none';
 const size=Math.min(bar*.55,35)*(s.symbolZoom||1);
 const glyph=show?Math.min(size,bar*.72):0;
 if(glyph)unifiedMark(c,mark,pad,bar*.50,glyph,'black',{family:s.family,d,dt});
 const label=pad+(glyph?glyph+Math.min(width*.032,14):0);
 const status=isNetwork?localHM(dt):val('cluster');
 const suffix=isNetwork?status:(w>335?'Cluster · ':'')+status;
 const tail=isNetwork?.28:.426;
 draw(t.title||title,label,bar*.50,right-label-width*(tail+.035),Math.min(bar*.53,39),'label','l',bar*.54,700);
 draw(suffix,right,bar*.50,width*tail,Math.min(bar*.424,29),isNetwork?'mono':'text','r',bar*.45,600);
 rail(pad,bar,width);
 const line=(x,y,W,H,level,limit,striped=false)=>{
  const X=Math.round(x),Y=Math.round(y-H/2),L=Math.round(W),B=Math.round(H),p=B<11?1:2;
  if(!Number.isFinite(level))return;
  const used=Math.round(L*Math.min(1,Math.max(0,level/limit)));
  c.fillStyle='black';c.fillRect(X,Y,L,B);
  c.fillStyle='white';c.fillRect(X+p,Y+p,L-2*p,B-2*p);
  c.fillStyle='black';c.fillRect(X,Y,used,B);
  if(striped&&used>5){
   c.save();c.beginPath();c.rect(X+p,Y+p,used-p*2,B-p*2);c.clip();
   c.strokeStyle='white';c.lineWidth=2;c.beginPath();
   for(let i=0;i<used+B;i+=7){c.moveTo(i+X,Y);c.lineTo(X+i-B,Y+B)}
   c.stroke();c.restore()
  }
  for(let i=1;i<4;i++){
   c.fillStyle=L*i/4<used?'white':'black';
   c.fillRect(X+Math.round(L*i/4),Y+p,p,B-2*p)
  }
 };
 return {pad,right,width,draw,rail,bar,line,val,m}
}

function drawLabNodes(c,w,h,t={},s={},d={},dt=new Date()){
 c.save();
 const {pad,right,width,draw,rail,bar,line,val}=labPanel(c,w,h,t,s,d,dt,'Hosts','chip',false);
 const cell=(h-bar)/2,tiny=cell<85,short=w<320;
 for(let i=0;i<2;i++){
  const key=i?'secondary':'primary',y=bar+i*cell;
  if(i)for(let x=pad;x<right-2;x+=7)rail(x,y,2);
  if(tiny&&w>400){
   draw(i?'Secondary':'Primary',pad,y+cell*.5,width*.27,cell*.38,'label','l',cell*.45,650);
   for(let k=0;k<2;k++){
    const label=k?'RAM':'CPU',value=val(label.toLowerCase()+(i+1),'%');
    draw(label+' '+value,pad+width*(.313+k*.352),y+cell*.33,width*.31,cell*.36,'label','l',cell*.36);
    line(pad+width*(.313+k*.352),y+cell*.75,width*.31,cell*.15,parseFloat(value),100,k)
   }
   continue
  }
  draw(i?'Secondary':'Primary',pad,y+cell*.185,width*.595,Math.min(38,cell*.236),'label','l',cell*.226,700);
  draw(val(key,' ms'),right,y+cell*.185,width*.364,Math.min(29,cell*.221),'mono','r',cell*.217,500);
  for(let k=0;k<2;k++){
   const x=pad+width*(k?.541:0),len=width*.459,label=k?'RAM':'CPU';
   const value=val(label.toLowerCase()+(i+1),'%'),stack=short&&!tiny;
   draw(label,x,y+cell*(stack?.397:.524),len*(stack?1:.364),Math.min(32,cell*.222),'label','l',cell*.207,600);
   draw(value,x+len,y+cell*(stack?.615:.519),len*(stack?.96:.605),Math.min(71,cell*(stack?.235:.355)),'value','r',cell*(stack?.204:.283),700);
   line(x,y+cell*.809,len,Math.max(5,Math.min(cell*.143*(s.barZoom||1),cell*.20)),parseFloat(value),100,k)
  }
 }
 c.restore()
}

function drawLabLinks(c,w,h,t={},s={},d={},dt=new Date()){
 c.save();
 const {pad,right,width,draw,rail,bar,line,val,m}=labPanel(c,w,h,t,s,d,dt,'Network','link',true);
 const leftNarrow=w<395,compact=h<210,body=h-bar;
 const metrics=[['internet','WAN ping',' ms'],['uptime24','24 h uptime','%'],['uptime30','30 d uptime','%']];
 const statsH=body*(compact?.55:leftNarrow?.392:.35);
 if(leftNarrow){
  const step=statsH/3;
  for(const [i,[key,label,unit]] of metrics.entries()){
   const y=bar+step*(i+.5);
   draw(label,pad,y,width*.49,Math.min(27,step*.59),'label','l',step*.58);
   draw(val(key,unit),right,y,width*.474,Math.min(39,step*.72),'value','r',step*.68,700)
  }
 }else{
  const col=width/3;
  for(const [i,[key,label,unit]] of metrics.entries()){
   const center=pad+col*(i+.5);
   if(i)rail(pad+col*i,bar+statsH*.218,2,Math.round(statsH*.565));
   draw(val(key,unit),center,bar+statsH*.374,col*.881,Math.min(69,statsH*.536),'value','c',statsH*.434,700);
   draw(label,center,bar+statsH*.786,col*.88,Math.min(29,statsH*.234),'label','c',statsH*.213,600)
  }
 }
 const top=bar+statsH;
 rail(pad,top,width);
 const keys=['router','dns','ha','bridge','backup'];
 const entries=keys.slice(0,compact?(leftNarrow?2:3):5).map(k=>[leftNarrow?m[k].short:m[k].label,val(k,' ms')]);
 if(compact&&!leftNarrow){
  const col=width/entries.length;
  entries.forEach(([label,value],i)=>{
   const x=pad+col*(i+.5);
   draw(label,x,top+(h-top)*.285,col*.88,Math.min(24,(h-top)*.292),'label','c',(h-top)*.273);
   draw(value,x,top+(h-top)*.686,col*.88,Math.min(34,(h-top)*.394),'value','c',(h-top)*.35,700)
  })
 }else{
  const row=(h-top)*.926/entries.length,off=top+(h-top)*.037;
  const max=Math.max(10,...entries.map(e=>parseFloat(e[1])||0));
  const limit=Math.ceil(max/10)*10;
  const spine=width>245,rad=Math.min(row*.15,8),cx=pad+rad+2;
  if(spine)rail(cx-1,off+row*.5,2,Math.round(row*(entries.length-1)));
  for(const [i,[label,value]] of entries.entries()){
   const y=off+row*(i+.5);
   if(spine){
    c.beginPath();c.arc(cx,y,rad,0,Math.PI*2);c.fillStyle='white';c.fill();c.strokeStyle='black';c.lineWidth=2;c.stroke();
    if(Number.isFinite(parseFloat(value))){c.beginPath();c.arc(cx,y,rad*.46,0,Math.PI*2);c.fillStyle='black';c.fill()}
   }
   const begin=spine?cx+rad+Math.min(15,width*.026):pad;
   draw(label,begin,y,pad+width*(leftNarrow?.58:.383)-begin,Math.min(30,row*.623),'label','l',row*.58,600);
   draw(value,right,y,width*(leftNarrow?.386:.204),Math.min(30,row*.64),'mono','r',row*.598,600);
   if(!leftNarrow)line(pad+width*.417,y,width*.355,Math.max(6,Math.min(21,row*.36*(s.barZoom||1))),parseFloat(value),limit)
  }
 }
 c.restore()
}

function drawAirReading(c,w,h,t,s,d,dt){
 const T=folioText(c,s),a=Math.min(w/285,h/240),z=Math.min(w*.26,h*.21,64*a*s.symbolZoom);
 const show=s.icons!=='off'&&t.icon!=='none';
 const flat=w>h*2.4;
 if(show)unifiedMark(c,t.icon,flat?w*.073:w/2-z/2,flat?h/2:h*.168,z,'black',{family:s.family,reading:{icon:'air',v:d.co2},d,dt});
 if(flat){
  const x=show?w*.08+z:w*.06;
  T(t.title||'Living room CO₂',x,h*.295,w*.45,h*.23,'title','l',h*.245);
  T(d.indoorRH+'% humidity',x,h*.692,w*.39,h*.235,'detail','l',h*.228);
  T(d.co2+' ppm',w*.94,h*.50,w*.389,h*.48,'main','r',h*.5)
 }else{
  T(t.title||'Living room CO₂',w/2,h*(show?.368:.22),w*.90,31*a,'title','c',h*.147);
  T(d.co2+' ppm',w/2,h*(show?.592:.5),w*.905,71*a,'main','c',h*.225);
  T(d.indoorRH+'% humidity',w/2,h*.843,w*.92,32*a,'detail','c',h*.143)
 }
}
function drawWeatherNow(c,w,h,t,s,d,dt){
 const T=folioText(c,s),r=readValues(d,dt),a=Math.min(w/340,h/480),side=w/h>1.24,show=s.icons!=='off'&&t.icon!=='none';
 const mark=d.rain>=70?(d.outside<0?'snow':'rain'):d.rain>=30?'cloud':sunDetails(d,dt).icon;
 const z=Math.min(side?w*.345:w*.49,(side?h*.71:h*.34)*Math.min(s.artZoom,s.symbolZoom));
 if(show)unifiedMark(c,t.icon||mark,side?w*.061:w*.5-z/2,side?h*.497:h*.336,z,'black',{family:s.family,d,dt});
 if(side){
  const start=show?w*.115+z:w*.08,W=w-start-w*.056;
  const title=t.title||'';
  if(title)T(title,start,h*.163,W,h*.148,'title','l',h*.156);
  T(r.outside.val,start,h*(title?.479:.388),W,h*(title?.37:.452),'main','l',h*.356);
  T(r.weather.val+' / '+r.wind.val,start,h*.787,W,h*.191,'detail','l',h*.181)
 }else{
  T(t.title||'Local forecast',w/2,h*.101,w*.875,44*a,'title','c',h*.104);
  T(r.outside.val,w/2,h*(show?.63:.456),w*.883,105*a,'main','c',h*.202);
  T(r.weather.val,w/2,h*(show?.805:.706),w*.89,38*a,'title','c',h*.109);
  T('Wind '+r.wind.val,w/2,h*.916,w*.89,31*a,'detail','c',h*.083)
 }
}

function drawHourTarget(c,w,h,t,s,d,dt){
 const T=folioText(c,s),a=Math.min(w/900,h/480),p=w*.053,b=w-2*p;
 const share=d.hourEstimate/d.hourGoal,scale=Math.max(1.19,share*1.11),left=d.hourGoal-d.hourEstimate;
 const x=p+b/scale,y=h*.545,filled=b*share/scale,H=Math.min(67*a*s.barZoom,h*.164);
 c.save();c.fillStyle=c.strokeStyle='#000';
 const large=w>=480;
 T(t.title||'This hour',p,h*.105,b*.66,43*a,'title','l',h*.102);
 T(two(dt.getHours())+':00 – '+two((dt.getHours()+1)%24)+':00',w-p,h*.105,b*.32,34*a,'detail','r',h*.088);
 line(c,s.internal,p,.204*h,w-p,.204*h,s.stroke);
 T(large?'Forecast':'Est.',p,.359*h,b*.263,43*a,'title','l',h*.106);
 T(num(d.hourEstimate)+' kWh',p+b*.27,h*.355,b*.49,91*a,'main','l',h*.173);
 T(Math.round(share*100)+'%',w-p,h*.355,b*.232,60*a,'main','r',h*.135);
 c.lineWidth=Math.max(1,3*a);c.strokeRect(p,y,b,H);
 c.fillRect(p,y,Math.min(filled,x-p),H);
 if(share>1){
  c.save();c.beginPath();c.rect(x,y,filled-(x-p),H);c.clip();
  for(let j=x-H;j<p+filled;j+=Math.max(4,11*a)){
   c.beginPath();c.moveTo(j,y+H);c.lineTo(j+H,y);c.stroke()
  }
  c.restore()
 }
 c.fillRect(x-2*a,y-16*a,4*a,H+32*a);
 c.beginPath();c.moveTo(x,y-8*a);c.lineTo(x-12*a,y-24*a);c.lineTo(x+12*a,y-24*a);c.closePath();c.fill();
 T('0',p,h*.762,b*.1,26*a,'detail','l',h*.068);
 T('Target  '+num(d.hourGoal)+' kWh',Math.min(x,w-p-b*.173),h*.762,b*.55,31*a,'title','c',h*.072);
 T(left>=0?'Below target':'Over target',p,h*.891,b*.53,43*a,'title','l',h*.104);
 T(num(Math.abs(left))+' kWh',w-p,h*.891,b*.45,58*a,'main','r',h*.112);
 c.restore()
}
function drawNetSummary(c,w,h,t,s,d,dt){
 const T=folioText(c,s),p=w*.045,cell=(w-2*p)/2,a=Math.min(w/560,h/180);
 const vals=[[(t.title||'Internet ping'),d.wan+' ms'],['24 h uptime','99.98%']];
 vals.forEach(([label,value],i)=>{
  const x=p+cell*(i+.5);
  T(label,x,h*.267,cell*.88,30*a,'title','c',h*.235);
  T(value,x,h*.663,cell*.88,52*a,'main','c',h*.395)
 });
 line(c,s.vertical,w/2,h*.16,w/2,h*.83,s.stroke)
}
function drawDated(c,w,h,t,s,d,dt){
 const T=folioText(c,s),p=Math.min(w*.06,30),b=w-2*p;
 const label=t.title||friendlyDate(dt,w>600);
 T(label,p,h/2,b*.73,Math.min(h*.56,w*.071),'title','l',h*.56);
 T(localHM(dt),w-p,h/2,b*.237,Math.min(h*.52,w*.063),'main','r',h*.52)
}
function drawForecastArt(c,w,h,t,s,d,dt){
 const T=folioText(c,s),pad=Math.min(32,w*.046),b=w-2*pad,n=Math.min(8,Math.max(2,Math.floor(b/97))),a=Math.min(w/610,h/420),unit=b/n;
 const pts=[];
 for(let i=0;i<n;i++){
  const stamp=new Date(+dt+(i+1)*3600000),hour=stamp.getHours(),lit=sunDetails(d,stamp).lit;
  const rain=Math.max(0,Math.min(100,Math.round(d.rain*[1.16,1,.77,.53,.41,.25,.12,.1][i])));
  const temp=d.outside+[.2,-.2,-.3,-.4,-.8,-1.2,-1.4,-1.6][i]*(lit&&hour<12?-1:1);
  pts.push({rain,temp,hour,lit,x:pad+unit*(i+.5)})
 }
 const hi=Math.max(...pts.map(x=>x.temp)),lo=Math.min(...pts.map(x=>x.temp));
 for(const p of pts)p.y=h*(.344+.141*(hi-p.temp)/Math.max(hi-lo,1));
 const head=t.title||'Next '+n+' hours';
 T(head,pad,h*.103,b*.41,36*a,'title','l',h*.106);
 if(w>470)T('Temperature & rain',w*.594,h*.103,b*.34,28*a,'detail','c',h*.109);
 T(localHM(dt),w-pad,h*.103,b*.19,30*a,'detail','r',h*.102);
 line(c,s.internal,pad,h*.196,w-pad,h*.196,s.stroke);
 c.save();c.beginPath();c.lineWidth=Math.max(2,s.stroke+1);c.strokeStyle='#000';
 pts.forEach((p,i)=>i?c.lineTo(p.x,p.y):c.moveTo(p.x,p.y));c.stroke();
 for(const {rain,temp,hour,lit,x,y} of pts){
  c.fillStyle='#fff';c.beginPath();c.arc(x,y,Math.max(2,5*a),0,2*Math.PI);c.fill();c.stroke();
  T(num(temp)+'°',x,y-h*.066,unit*.91,33*a,'main','c',h*.073);
  const sz=Math.min(unit*.59,h*.132*s.symbolZoom),cy=h*.607;
  const mark=rain>=60?(temp<0?'snow':'rain'):rain>=20?'cloud':lit?'sun':'moon';
  if(s.icons!=='off'&&t.icon!=='none')unifiedMark(c,mark,x-sz/2,cy,sz,'black',{family:s.family,d,dt});
  T(two(hour)+(unit<87?'':':00'),x,h*.744,unit*.89,32*a,'title','c',h*.081);
  const W=unit*.715,H=Math.max(3,Math.min(h*.049,11*s.barZoom));
  c.fillStyle='#000';c.lineWidth=Math.max(1,2*a);c.strokeRect(x-W/2,.83*h,W,H);c.fillRect(x-W/2,.83*h,W*rain/100,H);
  T(rain+'%',x,h*.932,unit*.87,27*a,'detail','c',h*.061)
 }
 c.restore()
}

const galleryDraw={air:drawAirReading,weather:drawWeatherNow,'net-summary':drawNetSummary,'hour-target':drawHourTarget,date:drawDated,forecast:drawForecastArt,lab:drawLabNodes,services:drawLabLinks,
 'leaf-time':drawLeafPage,'leaf-grid':drawLeafPage,'leaf-air':drawLeafPage,'leaf-gap':drawLeafPage,
 lounge:drawClimateRoom,sleep:drawClimateRoom,'studio-room':drawClimateRoom,'climate-air':drawClimateAir,
 github:drawSourceDesk,codex:drawDevBudget,'dev-queue':drawDevQueue,pipeline:drawPipeline,
 'arcade-run':drawArcadeRun,'pixel-village':drawPixelGarden,'game-clock':drawGameReadout,'game-car':drawGameReadout,'game-power':drawGameReadout,'game-weather':drawGameReadout,
 lights:drawLedger,appliances:drawLedger,'meter-card':drawLedger,'plug-bank':drawLedger,network:drawLedger,code:drawLedger,
 'next-event':drawBrief,agenda:drawBrief,prices:drawPriceArt
};
async function compose(list,sh=sheet(),opt={}){
 const pref=opt.pref||state.displayAll,dt=opt.at||new Date(),d=opt.data||state.readings;
 sh=useDisplay(sh,opt.original?{...pref,mode:'theme'}:pref,dt);

 await readyFonts;
 const out=document.createElement('canvas');out.width=1360;out.height=480;
 const c=out.getContext('2d',{willReadFrequently:true});c.fillStyle=sh.base.mode==='night'?'black':'white';c.fillRect(0,0,1360,480);
 await Promise.all(list.map(async(t,i)=>{
  t=viewTile(t,pref);
  const s=partStyle(sh,i);
  const family=t.keepTile?'auto':pref.content?.family||'auto';
  s.family=family;
  if(family==='none')s.icons='off';
  const sideImage=t.pairAsset?await getArt({kind:'picture',asset:t.pairAsset}):null;
  const alt=(t.kind==='printer1'&&d.print1===100)||(t.kind==='printer2'&&d.print2!==100);
  const base=(alt?'alt-':'')+t.kind+':'+t.w+':'+t.h;
  const id=(t.title||t.icon&&t.icon!=='none')&&Object.hasOwn(D.images,base+'!')?base+'!':base;
  const x=xpx(t.x),y=t.y*60,w=xpx(t.x+t.w)-x,h=t.h*60;
  const art=artKinds.includes(t.kind),img=art?await getArt(t):!Object.hasOwn(galleryDraw,t.kind)&&D.images[id]?await loadImage(id):null;
  c.save();c.translate(x,y);c.beginPath();c.rect(0,0,w,h);c.clip();
  c.fillStyle='#fff';c.fillRect(0,0,w,h);
  const off=Math.min(Math.min(w,h)*.105,s.inset+(s.border==='double'?7:s.border==='none'?0:4));
  c.save();
  c.translate(off,off);c.scale((w-2*off)/w,(h-2*off)/h);
  const at=pref.localTime?dt:new Date(2026,11,16,18,5);
  if(validReadout(t.readout))pairedReadings(c,w,h,t,s,d,at,sideImage);
  else if(Object.hasOwn(galleryDraw,t.kind))galleryDraw[t.kind](c,w,h,t,s,d,at);
  else if(t.kind==='sky-clock')drawSkyClock(c,w,h,t,s,d,at);
  else if(movingWidgets.includes(t.kind))drawLiving(c,w,h,t,s,d,pref.localTime?dt:new Date(2026,11,16,18,5));
  else if(art){
   c.artFace=s.font;
   const z=t.kind==='picture'?s.artZoom:t.kind==='symbol'?Math.min(1,s.symbolZoom):Math.min(1,s.scale/100);
   c.translate((1-z)*w/2,(1-z)*h/2);c.scale(z,z);drawArt(c,t,img,w,h,family,d,at)
  }
  else{
   if(t.kind==='clock'&&h>=230)bitClock(c,w,h,at,t,d,s);
   else if(img){
    const z=['house','fjord'].includes(t.kind)?s.artZoom:1;
    c.drawImage(img,w*(1-z)/2,h*(1-z)/2,w*z,h*z)
   }
   if(D.heads[id]){
    const hdr=D.heads[id].slice();hdr[0]=illustrativeText(t.kind,hdr[0],d,dt,pref.localTime);
    titleInk(c,t,hdr,s,w,h,id,d,at)
   }
   for(const [v,px,py,width,fs,weight,align,ink] of D.texts[id]||[]){
    const main=fs>=46||fs>=h*.23&&weight>=600;
    const font=main?s.font:s.body;
    const value=main?Math.round(fs*(s.scale/100)):Math.round(fs*s.detailZoom);
    const wt=main?s.weight:weight;
    typeFit(c,illustrativeText(t.kind,v,d,dt,pref.localTime),px,py,width,value,font,wt,align,ink?'white':'black',Math.max(12,Math.min(fs*(main?.93:1.01),2*Math.min(py,h-py)-2)))
   }
   for(const [x1,x2,my,tw] of D.rules[id]||[])line(c,s.internal,x1,my,x2,my,Math.min(4,Math.max(1,tw+s.stroke-2)));
   for(const [mx,y1,y2,tw] of D.vrules[id]||[])line(c,s.internal,mx,y1,mx,y2,Math.min(4,Math.max(1,tw+s.stroke-2)));
   for(const bar of D.steps[id]||[]){
    const next=bar.slice();next[3]=Math.max(4,Math.round(bar[3]*(t.kind==='battery'?Math.min(1,s.barZoom):s.barZoom)));next[4]=dynamicBar(t.kind,bar[4],d);meter(c,next,s)
   }
  }
  if(t.kind==='print-status'&&!t.readout&&(darkTile(s,i)||!opt.original&&paperMode(pref,dt)==='paper')){
   c.globalCompositeOperation='difference';c.fillStyle='white';c.fillRect(0,0,w,h)
  }
  c.restore();tileFrame(c,s,w,h);
  if(darkTile(s,i)){c.globalCompositeOperation='difference';c.fillStyle='white';c.fillRect(0,0,w,h)}
  c.restore()
 }));
 if(opt.tilesOnly)return out;
 if(opt.beforeSeams){
  opt.beforeSeams.width=out.width;opt.beforeSeams.height=out.height;
  opt.beforeSeams.getContext('2d').drawImage(out,0,0)
 }
 seams(c,list,sh);
 const pixels=c.getImageData(0,0,1360,480),a=pixels.data;
 for(let i=0;i<a.length;i+=4)a[i]=a[i+1]=a[i+2]=a[i]>135?255:0;
 c.putImageData(pixels,0,0);return out
}

function crop(){
 const t=sel(),w=xpx(t.x+t.w)-xpx(t.x),h=t.h*60,img=$('inspect');
 img.width=w;img.height=h;img.getContext('2d').drawImage(unframedTiles||$('paper'),xpx(t.x),t.y*60,w,h,0,0,w,h);
 img.classList.toggle('portrait',w/h<1);
 img.parentElement.classList.toggle('wide',w/h>=2.05||t.w>=12)
}
let unframedTiles;
async function paint(){
 const layer=document.createElement('canvas');
 const token=++renderToken;
 let out;
 if(onPi){
   try{out=await hubPreview(current,token)}
   catch(e){if(token===renderToken)hubPaintError(e.message);return}
   if(!out||token!==renderToken)return;
   layer.width=1360;layer.height=480;layer.getContext('2d').drawImage(out,0,0)
 }else out=await compose(clone(tiles()),sheet(),{beforeSeams:layer});
 if(token!==renderToken)return;
 unframedTiles=layer;
 $('paper').getContext('2d').drawImage(out,0,0);crop();
 setProfilePreview(current,out);queueMirror();if(screenBox.open)drawOutput()
}
function rail(){$('layoutCount').textContent=keys.length+' layouts';
 $('rail').innerHTML=keys.map((k,i)=>'<button class="profile" data-profile="'+k+'"><img alt="" src="data:image/png;base64,'+D.thumbs[k]+'"><div><small>'+String(i+1).padStart(2,'0')+'</small><span>'+safe(pname(k))+'</span><i></i></div></button>').join('');
 refreshRail()
}
function railState(){
 for(const el of $$('.profile')){
  const k=el.dataset.profile,active=k===current;
  el.setAttribute('aria-pressed',String(active));el.classList.toggle('current',active);
  const badge=el.querySelector('i');badge.style.cssText='display:flex;margin-left:auto';
  badge.innerHTML=state.order.includes(k)?ico('repeat'):'';
  el.title=pname(k)+(state.order.includes(k)?' · In rotation':'')
 }
 deskRail();syncProfileControls();updatePlayLabel();
}
function hint(message){
 const text=message||(preview?playing?'Playing rotation':(innerWidth<=695?'Menu → Export → Save PNG':'Export → Save PNG saves this screen.'):
 panel==='swap'?'Choose a second tile to swap positions.':window.innerWidth<620?'Tap a tile to edit. Use Swap to move it.':'Drag a tile to move or swap it. Pull the corner to resize.');
 $('hint').innerHTML=ico('hand')+'<span>'+safe(text)+'</span>';
}
function overlay(){
 $('layer').replaceChildren();$('layer').hidden=preview;$('face').classList.toggle('swap',panel==='swap');
 if(!preview)tiles().forEach((t,i)=>{
  const btn=document.createElement('button');Object.assign(btn.style,pos(t));
  btn.className='tile'+(i===index?' active':'');btn.dataset.tile=i;
  btn.setAttribute('aria-label',name(t)+', '+t.w+' by '+t.h);btn.setAttribute('aria-pressed',i===index);
  btn.title=name(t);btn.innerHTML='<span class="handle" title="Resize">'+ico('corner')+'</span>';$('layer').append(btn)
 });
 $('selected').hidden=preview;$('previewBar').hidden=!preview;
 $('tagName').textContent=name(sel());$('tagIcon').innerHTML=ico(icon(sel()));
 const desc=D.widgets[sel().kind].label;
 $('desc').textContent=(name(sel())===desc?'':desc+' · ')+sel().w+' × '+sel().h+' cells';
 $('previewText').textContent=pname(current)+(playing?' · '+(state.order.indexOf(current)+1)+' of '+state.order.length:(onPi?' · Pi preview':' · Sample readings'));
 action('play').innerHTML=ico(playing?'pause':'play')+(playing?'Pause':'Play rotation');
 action('delete').disabled=action('swap').disabled=tiles().length<2;
 action('undo').disabled=!history.length;action('redo').disabled=!future.length;
 action('reset').disabled=JSON.stringify(tiles())===JSON.stringify(D.profiles[current].tiles);
 $$('.switch button').forEach(el=>el.setAttribute('aria-pressed',el.dataset.act===(preview?'preview':'edit')));

 crop();hint();updatePlayLabel();showInclude();syncLib();showStyling();settingsBadge();showGaps();updateMetricsButton();deskState();
}
function render(){
 $('title').textContent=pname(current);$('drawer').hidden=true;if(!keepLibrary)panel='';
 overlay();railState();paint()
}
function go(k,tick=false){
 if(!keys.includes(k))return;
 if(!tick)stop();
 current=k;examplesCache.clear();index=Math.max(0,Math.min(tiles().length-1,originOf(k)==='at-home'?4:0));if(!tick)save();render()
}
const snapshot=()=>({current,index,items:clone(tiles()),styles:clone(state.appearances)});
function travel(from,to){
 if(!from.length)return;
 const p=from.pop(),f=state.layouts[p.current];
 to.push({current:p.current,index:Math.min(f.length-1,current===p.current?index:p.index),items:clone(f),styles:clone(state.appearances)});
 current=p.current;state.layouts[current]=p.items;index=p.index;state.appearances=p.styles;
 examplesCache.clear();save();render();refreshRail()
}
function commit(list,i=index,op='',appearance){
 if(!valid(list)){toast('Choose an open area of at least 3 × 2 cells.');return}
 if(JSON.stringify(list)!==JSON.stringify(tiles())||appearance&&!styleEqual(appearance,partStyle(sheet(),i))){
  storeHistory();
  if(state.appearances[current]){
   const m=sheet();
   if(op==='reset')m.parts={};
   if(op==='delete')m.parts=Object.fromEntries(Object.entries(m.parts).filter(([j])=>+j!==index).map(([j,a])=>[+j>index?+j-1:+j,a]))
  }
  if(appearance){
   const sh=sheet();sh.parts[i]=clone(appearance);state.appearances[current]=sh
  }
  state.layouts[current]=list;index=Math.min(list.length-1,i);save()
 }
 index=Math.max(0,Math.min(list.length-1,i));render()
}
const rect=t=>({x:t.x,y:t.y,w:t.w,h:t.h});
function swap(a,b){
 const p=clone(tiles());Object.assign(p[a],rect(tiles()[b]));Object.assign(p[b],rect(tiles()[a]));return p
}
function choose(i){
 if(panel==='swap'&&i!==index){commit(swap(index,i));return}
 index=i;rememberProfile();if(isLib()) {overlay();refreshTarget()} else openPanel('')
}
function update(changes,i=index){const list=clone(tiles());Object.assign(list[i],changes);return list}
function space(k){
 let best;const defs=D.widgets[k];
 for(let y=0;y<7;y++)for(let x=0;x<22;x++)for(let h=2;h<=Math.min(8-y,defs.h);h++)for(let w=3;w<=Math.min(24-x,defs.w);w++){
  const t={x,y,w,h,kind:k};
  if((!best||w*h>best.w*best.h)&&!tiles().some(a=>overlaps(t,a)))best=t
 }return best
}

function openPanel(key){
 if(libKeys.includes(key)||key==='add'){openLibrary(key);return}
 panel=panel===key?'':key;overlay();$('drawer').hidden=!panel;if(!panel)return;
 const t=sel(),titles={size:'Position and size',swap:'Swap with'};
 $('drawerTitle').textContent=titles[panel];
 if(panel==='size'){
  $('options').innerHTML='<form class="form" id="sizeForm">'+[['x','Column',1,t.x+1,22],['y','Row',1,t.y+1,7],['w','Width',3,t.w,24],['h','Height',2,t.h,8]].map(([key,title,min,value,max])=>'<label>'+title+'<input name="'+key+'" type="number" min="'+min+'" max="'+max+'" value="'+value+'" required></label>').join('')+'<button class="primary">Done</button></form><small>24 columns × 8 rows. Use arrows to move a focused tile or Shift + arrows to resize.</small>'
 }
 if(panel==='swap')$('options').innerHTML='<div id="swapList">'+tiles().map((v,i)=>i===index?'':'<button class="bordered" data-to="'+i+'">'+ico(icon(v))+safe(name(v))+'</button>').join('')+'</div>';
 if($('drawer').getBoundingClientRect().bottom>innerHeight)$('drawer').scrollIntoView({behavior:'smooth',block:'nearest'})
}

$('options').addEventListener('submit',e=>{
 e.preventDefault();const f=e.target;
 if(f.id==='sizeForm')commit(update({x:+f.x.value-1,y:+f.y.value-1,w:+f.w.value,h:+f.h.value}));

});

// Content is independent of grid geometry. Pictures and drafts never leave this browser.
// A rendered tile is a view over the saved source. Global appearance changes are reversible.
const CONTENT_DEFAULTS={density:'saved',layout:'saved',labels:'saved',marks:'saved',family:'auto',pair:'saved',share:'saved'};
state.displayAll.content={...CONTENT_DEFAULTS,...state.displayAll.content};
const AUTO_KEYS={
 grid:'grid daily rate hourCost peak solar',energy:'grid daily rate hourCost peak solar',room:'living indoorRH bedroom co2 workshop outside',
 rooms:'living bedroom workshop outside indoorRH co2',air:'co2 indoorRH living bedroom workshop outside',weather:'outside weather rain wind feels humidity',
 sensor:'workshop living bedroom outside indoorRH co2',ev:'charge range cable chargePower target toTarget',battery:'charge range target toTarget cable chargePower',
 range:'range cable charge target chargePower toTarget',departure:'range outside weather cable charge rain',
 printer1:'p1pct p1layer p1left p1bed p1finish p1nozzle',printer2:'p2pct p2layer p2left p2bed p2finish p2nozzle',
 'print-status':'p1status p2status p1pct p2pct p1left p2left',lab:'cpu1 cpu2 ram1 ram2 ha bridge',
 github:'prs issues shortUse weeklyUse shortFree weeklyFree',codex:'shortUse weeklyUse shortFree weeklyFree prs issues',
 'next-event':'event next later time date week',digital:'time date sunrise sunset dayPct sunLeft',date:'date time week next sunrise sunset'
};
const compactCount=t=>t.w*t.h<15?2:t.w*t.h<42?4:6;
function viewTile(t,pref){
 const g=t.keepTile?CONTENT_DEFAULTS:pref.content||CONTENT_DEFAULTS;
 let r=t.readout;
 if(!r&&AUTO_KEYS[t.kind]&&g.density!=='saved'){
  const n=g.density==='auto'?compactCount(t):+g.density;
  r=readPack(AUTO_KEYS[t.kind].split(' ').slice(0,n))
 }
 if(!validReadout(r))return t;
 const q={...r};
 if(g.layout!=='saved')q.format=g.layout;
 if(g.labels!=='saved')q.captions=g.labels==='show';
 if(g.marks!=='saved')q.art=g.marks;
 if(g.pair!=='saved')q.position=g.pair;
 if(g.share!=='saved')q.share=+g.share;
 const picture=q.picture===undefined&&t.kind==='picture'?t.asset:q.picture;
 return {...t,readout:q,pairAsset:q.position==='off'?null:picture}
}
function pairedReadings(c,w,h,t,s,d,dt,art){
 if(!art)return drawReadings(c,w,h,t,s,d,dt);
 const before=t.readout.position!=='after',side=w/h>=1.22;
 const share=clamp((t.readout.share||35)/100,.2,.6);
 const split=Math.round((side?w:h)*share),gap=Math.max(2,Math.min(10,split*.04));
 const aw=side?split:w,ah=side?h:split;
 c.save();c.translate(before?0:w-aw,before?0:h-ah);c.beginPath();c.rect(0,0,aw,ah);c.clip();
 const mult=(t.cover?Math.max:Math.min)((aw-gap*2)/art.naturalWidth,(ah-gap*2)/art.naturalHeight)*s.artZoom;
 const iw=art.naturalWidth*mult,ih=art.naturalHeight*mult;
 c.drawImage(art,(aw-iw)/2,(ah-ih)/2,iw,ih);c.restore();
 const start=before?split:(side?w:h)-split;
 if(side)line(c,s.vertical,start,gap,start,h-gap,s.stroke);
 else line(c,s.horizontal,gap,start,w-gap,start,s.stroke);
 c.save();c.translate(before&&side?split:0,before&&!side?split:0);
 const rw=side?w-split:w,rh=side?h:h-split;
 c.beginPath();c.rect(0,0,rw,rh);c.clip();drawReadings(c,rw,rh,t,s,d,dt);c.restore()
}
function prettyAsset(key){return dynamicIconCatalog.find(a=>a.id===key)?.label||pretty(key)}
function familyIcon(element,key,reading=null,sz=84){
 const c=document.createElement('canvas');c.width=c.height=sz;c.setAttribute('aria-hidden','true');
 unifiedMark(c.getContext('2d'),key,2,sz/2,sz-4,'black',{family:'auto',reading});
 element.append(c)
}
function suggestedSource(t){
 const group=sceneFor(t.asset)?.group||Object.entries(ICON_GROUPS).find(([k,v])=>v.includes(t.icon))?.[0];
 if(t.kind==='nameplate'){
  const source=Object.entries(NAMES).find(([k,names])=>names.includes(t.title))?.[0];
  if(source)return ({Development:'git',Gaming:'play',Household:'sensors',Travel:'ev',Workshop:'p1',Weather:'weather',Power:'energy',Planning:'agenda',Systems:'lab'})[source]||'rooms'
 }
 if(t.icon?.startsWith('ink-'))return ({temperature:'rooms',car:'ev',battery:'ev',printer:'p1',filament:'p1',power:'energy',cost:'energy',sun:'sky',moon:'sky',sunrise:'sky',sunset:'sky',clock:'sky',calendar:'agenda',rain:'weather',wind:'weather',chip:'lab',link:'lab'})[t.icon.slice(4)]||'rooms';
 return ({Development:'git',Gaming:'play',Household:'sensors',Travel:'ev',Workshop:'p1',Landscapes:'sky',Weather:'weather',Power:'energy',Systems:'lab',Planning:'agenda'})[group]||'rooms'
}
function pairedExamples(){
 return [
  ['fjord','Weather at the fjord','weather','outside wind rain sunset'],
  ['lighthouse','Day on the coast','digital','time sunrise sunset sunLeft'],
  ['house','Room conditions','rooms','living bedroom indoorRH co2'],
  ['cabin','Cabin temperatures','room','living outside gap workshop'],
  ['electric','Road trip','ev','charge range target cable'],
  ['charging','Charging stop','ev','charge range chargePower toTarget'],
  ['printing','Both printers','print-duo','p1pct p1left p2pct p2left'],
  ['plants','Window garden','air','living indoorRH co2 sunrise']
 ].map(([asset,label,kind,fields])=>({key:'paired-'+asset,group:'Pictures & readings',label,tile:{kind,readout:{...readPack(fields.split(' ')),picture:asset,share:35}}}))
}
function contentHelp(){
 return ddSettings.content.density==='saved'?'Select Detail view to preview reading settings. Saved tiles and rotation stay intact.':'The original data widgets show related readings from their own categories. Restore As designed to see their saved layouts.'
}

for(const k of ['lounge','sleep','studio-room','climate-air','leaf-grid','leaf-air','leaf-gap','leaf-time','game-clock','game-car','game-power','game-weather','dev-queue','pipeline','network','meter-card','plug-bank','appliances','lights','code','net-summary','hour-target']){
 AUTO_KEYS[k]=[...new Set([...(READ_SPECIAL[k]||'').split(' ').filter(Boolean),...groupKeys(Object.keys(READ_HOME).find(g=>READ_HOME[g].split(' ').includes(k)))])].join(' ')
}
const artKinds=['picture','symbol','nameplate'];
const libKeys=['replace','picture','icon','label','example'];
const libTitles={replace:'widgets',picture:'pictures',icon:'icons',label:'names',example:'examples'};
const isLib=()=>libKeys.includes(panel);
const pretty=s=>s.replace(/[-_]/g,' ').replace(/^./,x=>x.toUpperCase());
const dataPng='data:image/png;base64,';
const getImage=src=>{const img=new Image();img.src=src;return img.decode().then(()=>img)};
const artCache=new Map();
state.photos=(Array.isArray(state.photos)?state.photos:[]).filter(p=>p&&/^mine-[\da-f]+$/.test(p.id)&&typeof p.name==='string'&&typeof p.src==='string'&&p.src.startsWith(dataPng));
state.names=(Array.isArray(state.names)?state.names:[]).filter(n=>typeof n==='string'&&n.length>0&&n.length<=40);
for(const a of SCENES)a.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="600" viewBox="0 0 360 200">'+a.svg+'</svg>');
const sceneFor=id=>[...SCENES,...state.photos].find(a=>a.id===id);
function getArt(t){
 if(t.kind!=='picture')return null;
 const a=sceneFor(t.asset);if(!a)return null;
 if(!artCache.has(a.id))artCache.set(a.id,getImage(a.src).catch(()=>null));
 return artCache.get(a.id)
}
function centeredLabel(c,txt,x,y,w,h){
 if(!txt||w<=0||h<=0)return;
 const size=Math.min(105,Math.floor(h*.76)),words=txt.trim().split(/\s+/);
 let lines=[txt],font=0;
 const variants=[[txt]];
 for(let i=1;i<words.length;i++)variants.push([words.slice(0,i).join(' '),words.slice(i).join(' ')]);
 c.font=styleFont(c.artFace||0,700,100);
 for(const v of variants){
  const fitted=Math.floor(Math.min(size,h/(v.length*1.08),w*100/Math.max(...v.map(line=>c.measureText(line).width),1)));
  if(fitted>font){font=fitted;lines=v}
 }
 c.font=styleFont(c.artFace||0,700,Math.max(12,font));c.fillStyle='black';c.textAlign='center';
 lines.forEach((line,i)=>{const m=c.measureText(line);c.fillText(line,x+w/2,y+h/2+(i-(lines.length-1)/2)*font*1.08+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2,w)})
}
function drawArt(c,t,img,w,h,family,d,dt){
 const picon=(...args)=>unifiedMark(...args,{family:t.kind==='symbol'&&family==='none'?'auto':family,d,dt});
 const mark=t.icon==='none'||family==='none'&&t.kind!=='symbol'?'':t.icon||'', label=t.title||'';
 const pad=Math.round(Math.min(20,w*.05,h*.078)),aw=w-pad*2,ah=h-pad*2;
 if(t.kind==='picture'){
  const caption=label||mark?Math.round(Math.min(ah*.28,48)):0,ih=ah-caption;
  if(img){
   const scale=(t.cover?Math.max:Math.min)(aw/img.naturalWidth,ih/img.naturalHeight);
   const iw=img.naturalWidth*scale,sh=img.naturalHeight*scale;
   c.save();c.beginPath();c.rect(pad,pad,aw,ih);c.clip();
   c.drawImage(img,pad+(aw-iw)/2,pad+(ih-sh)/2,iw,sh);c.restore()
  }else centeredLabel(c,'Picture unavailable',pad,pad,aw,ih);
  if(caption){
   const s=Math.floor(caption*.81), off=mark?s+7:0;
   if(mark)picon(c,mark,label?pad:(w-s)/2,h-pad-caption*.4,s,'black');
   centeredLabel(c,label,pad+off,h-pad-caption*.88,aw-off,caption*.95)
  }
  return
 }
 const actual=t.kind==='symbol'?mark||'star':mark;
 if(!actual)return centeredLabel(c,label||'Name',pad,pad,aw,ah);
 const horizontal=label&&aw>ah*1.58;
 const span=Math.floor(horizontal?Math.min(ah*.78,aw*.25):Math.min(aw*.88,ah*(label?.57:.88)));
 picon(c,actual,horizontal?pad:(w-span)/2,horizontal||!label?h/2:pad+span*.54,span,'black');
 if(horizontal)centeredLabel(c,label,pad+span+15,pad,aw-span-15,ah);
 else if(label)centeredLabel(c,label,pad,pad+span*1.1,aw,ah-span*1.1)
}

let keepLibrary=false,category='All',libDrag=null,items=[],previousCategory={},previousScroll={},lastFocusItem=null;
function withLibrary(fn){
 keepLibrary=isLib();
 try{fn();if(keepLibrary)refreshTarget()}finally{keepLibrary=false}
}
function showInclude(){
 const btn=$('include'),on=state.order.includes(current),fixed=on&&state.order.length===1;
 btn.hidden=!!playing;
 btn.setAttribute('aria-pressed',String(on));
 const minutes=state.durations?.[current]||state.minutes;
 btn.innerHTML=ico(on?'repeat':'plus')+(on?fixed?'Fixed':'In rotation · '+minutes+' min':'Add to rotation');
 btn.title=on?(fixed?'Choose another dashboard to start a rotation':'Remove '+pname(current)+' from rotation'):'Add '+pname(current)+' to rotation'
}
$('include').onclick=()=>{
 if(state.order.includes(current)){
  if(state.order.length===1)return openRotation();
  state.order=state.order.filter(k=>k!==current)
 }else state.order.push(current);
 save();railState();showInclude();toast($('summary').textContent)
};
const caseSort=x=>x.toLocaleLowerCase();
const dataGroups=(obj,cb)=>Object.entries(obj).flatMap(([group,list])=>list.map(key=>cb(key,group)));
function libraryItems(){
 if(panel==='picture')return [...SCENES,...state.photos].map(a=>({group:a.group,label:a.name,key:a.id,src:a.src,user:a.group==='Mine',tile:{kind:'picture',asset:a.id}}));
 if(panel==='icon'){
  const opt=$('placement').value==='apply'?[{group:'',label:'Default',key:'auto'},{group:'',label:'None',key:'none'}]:[];
  return [...opt,...dataGroups(ICON_GROUPS,(key,group)=>({group,key,label:prettyAsset(key),tile:{kind:'symbol',icon:key}}))]
 }
 if(panel==='label')return dataGroups({...NAMES,Mine:state.names},(key,group)=>({group,key,label:key,user:group==='Mine',tile:{kind:'nameplate',title:key}}));
 if(panel==='example')return [...featuredExamples(),...pairedExamples(),...Object.keys(READ_GROUPS).map(g=>{
 const kind=(READ_HOME[g]||'sensor').split(' ')[0],tile={kind,readout:readPack(groupKeys(g).filter(Boolean).slice(0,4))};
 return {key:'read-four-'+g,group:'Four readings',label:mGroupName(g),tile}
}),...EXAMPLES.map(({id,group,kind,name,title,icon})=>({key:id,group,label:name,tile:{kind,title,icon}})),...state.examples];
 return widgetKeys.map(kind=>{const d=D.widgets[kind];return {key:kind,group:d.group,label:d.label,tile:{kind}}})
}
function syncLib(){
 const visible=isLib()&&!preview;
 $('library').hidden=!visible;$('deck').classList.toggle('browsing',visible);
 if(!visible)return;
 action('add').classList.toggle('on',$('placement').value==='add');
}
function openLibrary(which){
 const adding=which==='add';
 if(adding&&isLib()){
  $('placement').value=$('placement').value==='add'?(isAttach()?'apply':'replace'):'add';
  $('placement').onchange();return
 }
 const next=adding?'replace':which;
 if(panel===next){if(!adding&&$('placement').value==='add'){$('placement').value=isAttach()?'apply':'replace';$('placement').onchange()}return}
 if(isLib())previousScroll[panel]=$('gallery').scrollTop;
 const wasAdding=isLib()&&$('placement').value==='add';
 panel=next;
 $('drawer').hidden=true;
 $('search').value='';$('search').placeholder='Search '+libTitles[panel];
 $('placement').innerHTML=(isAttach()?'<option value="apply">'+(panel==='label'?'Rename tile':'Change icon')+'</option>':'')+
  '<option value="replace">Replace tile</option><option value="add">Add tile</option>';
 if(panel==='picture'){
  const option=new Option('Pair with readings','pair');$('placement').add(option,$('placement').options[1]);
  if(validReadout(sel().readout))$('placement').value='pair'
 }
 if(adding||wasAdding)$('placement').value='add';
 $('upload').hidden=panel!=='picture';$('titleForm').hidden=panel!=='label';
 $('saveExample').hidden=panel!=='example';
 $('gallery').className='show-'+panel;
 category=previousCategory[panel]||'All';
 overlay();populate();refreshTarget(false);
 $('gallery').scrollTop=previousScroll[panel]||0;
 requestAnimationFrame(()=>{
  const b=$('deck').getBoundingClientRect();
  revealLibrary();
  if(panel==='label'&&innerWidth>=900)$('customLabel').focus({preventScroll:true})
 })
}
const isAttach=()=>panel==='label'||panel==='icon';
function refreshTarget(repaint=true){
 if(!isLib())return;
 const t=sel(),mode=$('placement').value, add=mode==='add',hasSpace=add&&space('clock');
 const op=add?(gapDestination(null)?'Fill '+gapDestination(null).w+' × '+gapDestination(null).h:hasSpace?'Add to free space':'Split '+name(t)):mode==='apply'?(panel==='icon'?'Change the icon on ':'Rename ')+name(t):'Replace '+name(t);
 $('instruction').textContent=(mode==='pair'?'Pair with '+name(t):op)+(innerWidth>620?' · Click a choice or drag it onto the display.':' · Tap a choice to apply.');
 $('placement').title=op;refreshIntent();
 if(panel==='label'){
  $('customLabel').value=mode==='apply'?t.title||'':'';
  $('customLabel').placeholder=mode==='apply'?'Rename '+name(t):'Type a name';
  $('defaultName').hidden=mode!=='apply'
 }
 const fitting=$('fitPicture');fitting.hidden=panel!=='picture'||t.kind!=='picture';
 fitting.textContent=t.cover?'Fit picture':'Fill tile';
 if(repaint)updateCards()
}
function updateCards(){
 for(const b of $$('#gallery [data-card]')){
  const a=items[+b.dataset.card];if(!a)continue;
  const t=sel(),active=panel==='label'?a.key===t.title:panel==='icon'?a.key===(t.icon||'auto'):panel==='picture'?a.key===($('placement').value==='pair'?t.readout?.picture:t.asset):panel==='example'?t.kind===a.tile.kind&&t.title===a.tile.title&&t.icon===a.tile.icon&&t.asset===a.tile.asset&&JSON.stringify(t.readout)===JSON.stringify(a.tile.readout):t.kind===a.key;
  b.setAttribute('aria-pressed',String(active));
  if(panel==='example'&&a.tile&&b.querySelector('img')){
   const dest=placement(a,index),target=dest?dest.list[dest.idx]:{...a.tile,...rect(t)};
   b.querySelector('.example-fit')?.remove();
   const d=detailsFor(target),fit=document.createElement('small');
   fit.className='example-fit';fit.textContent=d?'Compact · '+d.w+' × '+d.h+' for detail':target.w+' × '+target.h+' cells';
   if(d)fit.classList.add('advisory');
   b.title=a.label+(d?' · '+d.label+' needs '+d.w+' × '+d.h+' cells':'');
   b.append(fit);previewTile(a,b.querySelector('img'),target,dest?.idx??index)
  }
 }
}
function populate(){
 items=libraryItems();
 const standard=[...new Set(items.map(a=>a.group).filter(Boolean))];
 const cats=['All',...collections().map(c=>c.name),...standard];
 if(!cats.includes(category))category='All';
 $('categories').innerHTML=cats.map(g=>'<button data-group="'+safe(g)+'" aria-pressed="'+(g===category)+'">'+safe(g)+'</button>').join('');
 const bar=$('categories'),active=bar.querySelector('[aria-pressed=true]');
 if(active)bar.scrollLeft=active.offsetLeft-bar.offsetLeft-(bar.clientWidth-active.offsetWidth)/2;
 displayCards()
}
$('categories').onclick=e=>{
 const b=e.target.closest('[data-group]');if(!b)return;
 category=b.dataset.group;previousCategory[panel]=category;
 $('search').value='';
 for(const n of $$('#categories button'))n.setAttribute('aria-pressed',String(n===b));
 displayCards()
};
$('placement').onchange=()=>{syncLib();populate();refreshTarget()};
$('search').oninput=()=>{
 category='All';for(const b of $$('#categories button'))b.setAttribute('aria-pressed',String(b.dataset.group===category));
 displayCards()
};
$('fitPicture').onclick=()=>withLibrary(()=>commit(update({cover:!sel().cover})));
const examplesCache=new Map();
async function previewTile(a,el,target={w:8,h:4},idx=0){
 const t=a.tile,{w,h}=target;
 const style={...a.appearance||partStyle(sheet(),idx)};
 style.mode=darkTile(style,idx)?'night':'paper';
 const key=JSON.stringify([a.key,w,h,style]);el.previewKey=key;
 if(!examplesCache.has(key)){
  const job=(async()=>{
   const c=await compose([{...t,w,h,x:0,y:0}],{base:style,parts:{}}),o=document.createElement('canvas');o.width=xpx(w);o.height=h*60;
   o.getContext('2d').drawImage(c,0,0);return o.toDataURL()
  })();
  examplesCache.set(key,job);if(examplesCache.size>120)examplesCache.delete(examplesCache.keys().next().value)
 }
 const src=await examplesCache.get(key);if(el.isConnected&&el.previewKey===key)el.src=src
}
function displayCards(){
 const query=caseSort($('search').value.trim()).split(/\s+/),g=$('gallery'),mode=panel,fr=document.createDocumentFragment();
 let count=0;
 const folder=collections().find(g=>g.name===category);
 for(const [i,a] of items.entries()){
  if(folder?!folder.keys.includes(a.key):category!=='All'&&a.group!==category)continue;
  const tokens=caseSort([a.label,a.key,a.group,a.tile?.title,a.tile?.icon,D.widgets[a.tile?.kind]?.label].join(' '));
  if(query.some(t=>!tokens.includes(t)))continue;
  count++;
  const wrap=document.createElement('div'),b=document.createElement('button');
  b.className='choice';b.dataset.card=i;wrap.className='lib-card';
  if(mode==='replace')b.dataset.kind=a.key;
  if(mode==='picture')b.dataset.scene=a.key;
  if(mode==='icon')b.dataset.mark=a.key;
  if(mode==='example')b.dataset.example=a.key;
  if(mode==='label')b.dataset.title=a.key;
  b.title=a.label+(a.group?' · '+a.group:'');
  if(mode==='picture'||mode==='example'){
   const img=document.createElement('img');img.alt='';img.draggable=false;b.append(img);
   if(mode==='picture')img.src=a.src
  }else if(mode==='icon'&&a.key.startsWith('ink-'))familyIcon(b,a.key);else if(mode==='replace'||mode==='icon')b.innerHTML=ico(mode==='replace'?D.widgets[a.key].icon:a.key);
  const label=document.createElement('span');label.textContent=a.label;b.append(label);
  b.insertAdjacentHTML('beforeend','<i class="drag-grip" aria-hidden="true">'+ico('grip')+'</i>');
  wrap.append(b);
  if(a.user){
   const rm=document.createElement('button');rm.dataset.remove=i;rm.className='removeMine';rm.title='Remove '+a.label+' from library';rm.setAttribute('aria-label',rm.title);rm.innerHTML=ico('close');wrap.append(rm)
  }
  fr.append(wrap)
 }
 if(!count){const none=document.createElement('p');none.textContent=folder?'Use the folder button to add items to this category.':'No matches. Try another search.';fr.append(none)}
 g.replaceChildren(fr);g.scrollTop=0;updateCards();$('numResults').textContent=count+' of '+items.length
}

function vacantSpot(tile,point){const targeted=gapDestination(point);if(targeted)return targeted;
 if(!point)return space(tile.kind);
 // Choose the largest rectangle containing the pointer, biased towards the centre.
 const d=D.widgets[tile.kind];let best,score=-Infinity;
 const px=Math.floor(point.x),py=Math.floor(point.y);
 for(let y=Math.max(0,py-d.h+1);y<=py;y++)for(let x=Math.max(0,px-d.w+1);x<=px;x++){
  for(let h=Math.max(py-y+1,2);h<=Math.min(d.h,8-y);h++)for(let w=Math.max(px-x+1,3);w<=Math.min(d.w,24-x);w++){
   const t={x,y,w,h},s=1000*w*h-((x+w/2-point.x)**2+(y+h/2-point.y)**2);
   if(s>score&&!tiles().some(o=>overlaps(o,t))){score=s;best=t}
  }
 }
 return best
}
function placement(a,i,point,mode=$('placement').value){
 const old=tiles()[i],target=old&&rect(old);
 if(mode==='pair'&&panel==='picture'){
  if(!old)return;
  const r=validReadout(old.readout)?clone(old.readout):readPack(defaultKeys(old).slice(0,Math.min(4,compactCount(old))));
  r.picture=a.key;r.position=r.position==='after'?'after':'before';r.share=r.share||35;
  return {list:update({readout:r},i),idx:i,text:'Pair with '+name(old)}
 }
 if(i<0&&mode==='apply')return;
 if(i<0||mode==='add'){
  const vacancy=vacantSpot(a.tile,i<0?point:null);
  if(vacancy)return {list:[...tiles(),{...a.tile,...rect(vacancy)}],idx:tiles().length,text:'Add '+a.label};
  if(!old)return;
  const w=Math.floor(old.w/2),h=Math.floor(old.h/2);
  if(w<3&&h<2)return;
  const side=w>=3&&(old.w>old.h*1.65||h<2),list=update(side?{w}:{h},i);
  const extra=side?{...target,x:old.x+w,w:old.w-w}:{...target,y:old.y+h,h:old.h-h};
  return {list:[...list,{...a.tile,...extra}],idx:list.length,text:'Split '+name(old)}
 }
 if(mode==='replace'){
  const list=clone(tiles());list[i]={...a.tile,...target};return {list,idx:i,text:'Replace '+name(old)}
 }
 if(panel==='icon'&&old.kind==='symbol'&&a.key==='none'&&!old.title)return;
 const delta=panel==='icon'?{icon:a.key==='auto'?undefined:a.key}:{title:a.label};
 if(panel==='label'&&old.kind==='nameplate'&&!a.label)delta.title='Name';
 if(panel==='icon'&&old.kind==='symbol'&&a.key==='none')delta.kind='nameplate';
 return {list:update(delta,i),idx:i,text:panel==='icon'?'Change icon':'Rename '+name(old)}
}
function applyChoice(a,result){
 if(!result||!valid(result.list)){
  toast($('placement').value==='add'?'Choose a bigger tile to split or make space first.':'Choose a tile that can show this item.');return false
 }
 const add=$('placement').value==='add';
 if(add)$('placement').value=isAttach()?'apply':'replace';
 withLibrary(()=>commit(result.list,result.idx,'',a.appearance));
 if(add)populate();
 return true
}
$('titleForm').onsubmit=e=>{
 e.preventDefault();
 const s=$('customLabel').value.trim(),a={key:s,label:s,tile:{kind:'nameplate',title:s}};
 if(!s&&$('placement').value!=='apply')return toast('Enter a name.');
 if(applyChoice(a,placement(a,index))&&s&&!Object.values(NAMES).flat().includes(s)&&!state.names.includes(s)){
  state.names=[s,...state.names].slice(0,100);
  save();populate()
 }
};
$('defaultName').onclick=()=>{$('customLabel').value='';$('titleForm').requestSubmit()};
$('gallery').onclick=e=>{
 const rm=e.target.closest('[data-remove]');
 if(rm){
  const item=items[+rm.dataset.remove];
  if(panel==='picture'){
   if(Object.values(state.layouts).some(list=>list.some(t=>t.asset===item.key||t.readout?.picture===item.key)))return toast('This picture is still used by a dashboard.');
   if(state.examples.some(a=>a.tile.asset===item.key||a.tile.readout?.picture===item.key))return toast('This picture is still used by a saved example.');
   if([...history,...future].some(h=>h.items.some(t=>t.asset===item.key||t.readout?.picture===item.key)))return toast('Undo still uses this picture. Reopen the draft first.');
   state.photos=state.photos.filter(o=>o.id!==item.key);artCache.delete(item.key)
  }else if(panel==='example')state.examples=state.examples.filter(a=>a.key!==item.key);
  else state.names=state.names.filter(n=>n!==item.key);
  for(const c of collections())c.keys=c.keys.filter(k=>k!==item.key);
  save();populate();return
 }
 const b=e.target.closest('[data-card]');if(!b||suppress)return;
 const a=items[+b.dataset.card];applyChoice(a,placement(a,index))
};
// Mouse drag anywhere on the card. A touch grip keeps vertical browsing available.
$('gallery').onpointerdown=e=>{
 const b=e.target.closest('[data-card]');
 if(!b||!e.isPrimary||e.button!==0||drag||libDrag||(e.pointerType==='touch'&&!e.target.closest('.drag-grip')))return;
 libDrag={id:e.pointerId,x:e.clientX,y:e.clientY,a:items[+b.dataset.card],button:b,active:false};
 b.setPointerCapture(e.pointerId)
};
function showDrop(d,e){
 const p=gridpoint(e),idx=tiles().findIndex(t=>inside(p,t)),within=inside(p,{x:0,y:0,w:24,h:8});
 const g=$('target'),badge=$('flyout');
 const result=within?placement(d.a,idx,p):null;
 d.result=result&&valid(result.list)?result:null;
 g.hidden=!within||(!d.result&&idx<0);
 if(!g.hidden){
  const target=d.result?d.result.list[d.result.idx]:tiles()[idx];
  Object.assign(g.style,pos(target));g.classList.toggle('bad',!d.result);
  g.firstChild.textContent=d.result?innerWidth<620?'Drop':d.result.text:'No space'
 }
 badge.hidden=within&&!!d.result;
 badge.textContent=within?'Choose another spot':d.a.label;
 badge.style.left=clamp(e.clientX+12,4,innerWidth-badge.offsetWidth-5)+'px';
 badge.style.top=Math.max(4,e.clientY-42)+'px'
}
$('gallery').onpointermove=e=>{
 const d=libDrag;if(!d||e.pointerId!==d.id)return;
 if(!d.active&&Math.hypot(e.clientX-d.x,e.clientY-d.y)<5)return;
 if(!d.active){
  d.active=true;d.button.classList.add('carried');$('face').classList.add('moving');
  const autoscroll=()=>{
   if(d!==libDrag)return;
   if(d.latest.clientY<50&&$('face').getBoundingClientRect().top<0){
    (document.fullscreenElement||window).scrollBy(0,-14);showDrop(d,d.latest)
   }
   requestAnimationFrame(autoscroll)
  };
  requestAnimationFrame(autoscroll)
 }
 d.latest=e;showDrop(d,e)
};
function cancelLibDrag(){
 const d=libDrag;if(!d)return;
 libDrag=null;
 if(!d.active)return;
 d.button.classList.remove('carried');$('face').classList.remove('moving');$('target').hidden=$('flyout').hidden=true;
 suppress=true;setTimeout(()=>suppress=false,0)
}
function dropItem(e){
 const d=libDrag;if(!d||e.pointerId!==d.id)return;
 if(d.active&&e.type==='pointerup')showDrop(d,e);
 cancelLibDrag();
 if(e.type==='pointerup'&&d.active&&d.result)applyChoice(d.a,d.result)
}
for(const ev of ['pointerup','pointercancel','lostpointercapture'])$('gallery').addEventListener(ev,dropItem);
$('upload').onclick=()=>$('photo').click();
$('photo').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 e.target.value='';
 if(!['image/jpeg','image/png','image/webp','image/avif'].includes(file.type)||file.size>20*1024*1024)return toast('Choose a JPEG, PNG, WebP or AVIF up to 20 MB.');
 const url=URL.createObjectURL(file);
 try{
  const img=await getImage(url);
  const ratio=Math.min(1,1080/img.naturalWidth,640/img.naturalHeight);
  const c=document.createElement('canvas');
  const w=c.width=Math.max(1,Math.round(img.naturalWidth*ratio)),h=c.height=Math.max(1,Math.round(img.naturalHeight*ratio));
  const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,w,h);ctx.imageSmoothingQuality='high';ctx.drawImage(img,0,0,w,h);
  const im=ctx.getImageData(0,0,w,h),data=im.data;
  // Floyd-Steinberg error diffusion, preserving the e-paper's two available tones.
  const level=new Float32Array(w*h);
  for(let i=0,j=0;i<w*h;i++,j+=4)level[i]=data[j]*.299+data[j+1]*.587+data[j+2]*.114;
  for(let i=0;i<w*h;i++){
   const x=i%w,v=level[i]>127?255:0,err=(level[i]-v)/16;
   data[i*4]=data[i*4+1]=data[i*4+2]=v;
   if(x<w-1)level[i+1]+=err*7;
   if(i+w<w*h){if(x>0)level[i+w-1]+=err*3;level[i+w]+=err*5;if(x<w-1)level[i+w+1]+=err}
  }
  ctx.putImageData(im,0,0);
  const src=c.toDataURL(),id='mine-'+crypto.getRandomValues(new Uint32Array(2)).reduce((s,v)=>s+v.toString(16),'');
  if(state.photos.some(p=>p.src===src))toast('This picture is already in Mine.');
  else{
   const photo={id,src,name:file.name.replace(/\.[^.]+$/,'').slice(0,40)||'My picture',group:'Mine'};
   const next=[photo,...state.photos];
   if(JSON.stringify(next).length>2100000)return toast('Picture storage is full. Remove an unused picture first.');
   state.photos=next;save()
  }
  if(panel==='picture'){category=previousCategory.picture='Mine';$('search').value='';populate()}
 }catch{toast('This picture could not be read. Try a different file.')}
 finally{URL.revokeObjectURL(url)}
};

// Save a reusable tile without capturing the position or size of the original.
state.examples=Array.isArray(state.examples)?state.examples.filter(a=>a&&a.tile&&valid([{...a.tile,x:0,y:0,w:8,h:4}])&&typeof a.label==='string'&&a.group==='Mine'):[];
state.folders=Object.fromEntries(libKeys.map(key=>[key,Array.isArray(state.folders?.[key])?state.folders[key].filter(f=>f&&typeof f.name==='string'&&Array.isArray(f.keys)):[]]));
const collections=()=>state.folders[panel]||[];
$('saveExample').onclick=()=>{
 const {x,y,w,h,...tile}=sel();
 const appearance=partStyle(sheet(),index);
 appearance.mode=darkTile(appearance,index)?'night':'paper';
 const duplicate=state.examples.some(a=>JSON.stringify(a.tile)===JSON.stringify(tile)&&JSON.stringify(a.appearance)===JSON.stringify(appearance));
 if(!duplicate){
  const key='preset-'+crypto.getRandomValues(new Uint32Array(2)).join('-');
  state.examples.unshift({key,tile:clone(tile),appearance,label:name(sel()),group:'Mine',user:true});
  save()
 }
 category=previousCategory.example='Mine';$('search').value='';populate();toast(duplicate?'Already saved in Mine.':'Saved in Examples › Mine.')
};
const groupBox=$('groupEditor');
let checkedKeys=new Set(),groupChoices=[];
function countGroup(){
 const name=$('groupName').value.trim();
 const clash=['All','Mine',...items.map(a=>a.group),...collections().filter((f,i)=>i!==Number($('groupPick').value)).map(f=>f.name)].some(s=>s&&caseSort(s)===caseSort(name));
 $('saveGroup').disabled=!name||!checkedKeys.size||clash;
 $('groupResult').textContent=clash?'Choose a unique name':checkedKeys.size+' selected';
 $('dropGroup').textContent='Delete category'
}
function drawGroup(){
 const q=caseSort($('groupFilter').value.trim()),grid=$('groupItems');
 grid.replaceChildren();
 groupChoices.forEach((a,i)=>{
  if(!caseSort([a.label,a.key,a.group].join(' ')).includes(q))return;
  const entry=document.createElement('button');entry.type='button';entry.dataset.pick=i;
  entry.setAttribute('aria-pressed',String(checkedKeys.has(a.key)));
  if(panel==='picture'||panel==='example'){
   const img=document.createElement('img');img.alt='';entry.append(img);
   if(panel==='picture')img.src=a.src;else previewTile(a,img)
  }else if(panel==='icon'||panel==='replace')entry.innerHTML=ico(panel==='icon'?a.key:D.widgets[a.key].icon);
  const span=document.createElement('span');span.textContent=a.label;entry.append(span);
  entry.insertAdjacentHTML('beforeend',ico('check'));grid.append(entry)
 });
 if(!grid.childElementCount)grid.textContent='No matches.';
 grid.scrollTop=0;countGroup()
}
function loadGroup(){
 const f=collections()[Number($('groupPick').value)];
 checkedKeys=new Set(f?.keys.filter(k=>groupChoices.some(v=>v.key===k))||[]);
 $('groupName').value=f?.name||'';$('dropGroup').hidden=!f;$('groupFilter').value='';
 drawGroup()
}
$('organize').onclick=()=>{
 groupChoices=items.filter(a=>a.tile);
 $('groupTitle').textContent=pretty(libTitles[panel])+' · Categories';
 $('groupPick').replaceChildren(new Option('New category','-1'),...collections().map((f,i)=>new Option(f.name,i)));
 $('groupPick').value=String(collections().findIndex(f=>f.name===category));
 $('groupItems').className=panel;loadGroup();groupBox.showModal()
};
$('groupPick').onchange=loadGroup;
$('groupFilter').oninput=drawGroup;
$('groupName').oninput=countGroup;
$('groupItems').onclick=e=>{
 const b=e.target.closest('[data-pick]');if(!b)return;
 const k=groupChoices[Number(b.dataset.pick)].key;
 if(checkedKeys.has(k))checkedKeys.delete(k);else checkedKeys.add(k);
 b.setAttribute('aria-pressed',String(checkedKeys.has(k)));countGroup()
};
$('exitGroup').onclick=()=>groupBox.close();
function finishGroup(next){
 category=previousCategory[panel]=next;save();groupBox.close();$('search').value='';populate()
}
$('dropGroup').onclick=()=>{
 const i=Number($('groupPick').value);if(i<0)return;
 if($('dropGroup').textContent==='Delete category'){$('dropGroup').textContent='Confirm delete';return}
 collections().splice(i,1);finishGroup('All')
};
$('groupForm').onsubmit=e=>{
 e.preventDefault();if($('saveGroup').disabled)return;
 const i=Number($('groupPick').value),item={name:$('groupName').value.trim(),keys:[...checkedKeys]};
 if(i<0)collections().push(item);else collections()[i]=item;
 finishGroup(item.name)
};

// Rotation drafts only touch editor state when saved.
const {openRotation, startPlay, stop, updatePlayLabel} = (() => {
  const dialog = $('rotation');
  const inRange = n => Number.isInteger(n) && n >= 1 && n <= 1440;
  const lengthFor = (s, key) => inRange(s.durations?.[key]) ? s.durations[key] : s.minutes;
  const cycle = s => s.order.reduce((sum, key) => sum + lengthFor(s, key), 0);
  const format = min => min < 60 ? min+' min' : Math.floor(min/60)+' h'+(min%60 ? ' '+min%60+' min' : '');
  let draft, rows, dragging, fastMode = state.quickPreview === true;
  function summary(s) {
    const count = s.order.length;
    if (!count) return 'Select at least one dashboard';
    if (count === 1) return '1 dashboard · Fixed display';
    return count+' dashboards · '+format(cycle(s))+' loop';
  }

  function stop() {
    clearTimeout(playing?.timer);
    playing = null;
  }
  function updatePlayLabel() {
    $('summary').textContent = summary(state);
    const play = action('play'), fixed = state.order.length === 1;
    const label = playing ? 'Stop' : fixed ? 'Show fixed dashboard' : fastMode ? 'Play · 5s each' : 'Play in real time';
    if (play.textContent !== label) play.innerHTML = (playing ? '<svg aria-hidden="true" viewBox="0 0 24 24"><rect x="5" y="5" width="14" height="14" rx="2" fill="currentColor"/></svg>' : ico('play'))+label;
    play.title = label;
    if (!preview) return;
    if (!playing) {
      $('previewText').textContent = pname(current)+(fixed && current === state.order[0] ? ' · Fixed dashboard' : (onPi?' · Pi preview':' · Sample readings'));
      return;
    }
    const p = playing, index = p.keys.indexOf(current), next = p.keys[(index+1)%p.keys.length];
    const left = Math.max(0, Math.ceil((p.until-Date.now())/1000));
    const countdown = (left >= 3600 ? Math.floor(left/3600)+':' : '') +
      String(Math.floor(left/60)%60).padStart(2,'0')+':'+String(left%60).padStart(2,'0');
    $('previewText').textContent = pname(current)+' · '+(index+1)+'/'+p.keys.length+' · Next '+pname(next)+' in '+countdown;
    const info = (p.fast ? 'Quick preview · 5 seconds per dashboard' : 'Real time · '+format(lengthFor(state,current))+' on this dashboard')+' · '+format(cycle(state))+' scheduled loop';
    if ($('hint').textContent !== info) $('hint').innerHTML = ico('repeat')+'<span>'+safe(info)+'</span>';
  }
  function tick(first = false) {
    const p = playing;
    if (!p) return;
    clearTimeout(p.timer);
    // Resolve against a wall-clock origin, even after sleep or background throttling.
    const now = Date.now(), elapsed = Math.max(0, now-p.start) % p.period;
    const i = p.ends.findIndex(end => end > elapsed);
    p.until = now+p.ends[i]-elapsed;
    if (first || current !== p.keys[i]) go(p.keys[i], true);
    else updatePlayLabel();
    if (!document.hidden) p.timer = setTimeout(tick, (p.until-now-1)%1000+1);
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) clearTimeout(playing?.timer);
    else tick();
  });
  window.addEventListener('pageshow', () => tick());
  function startPlay(fast = true) {
    if (!state.order.length) return openRotation();
    stop();
    preview = true;
    if (state.order.length === 1) return go(state.order[0], true);
    if (arguments.length) fastMode = fast;
    let period = 0;
    const ends = state.order.map(key => period += fastMode ? 5000 : lengthFor(state,key)*60000);
    playing = {keys:state.order.slice(), fast:fastMode, start:Date.now(), ends, period};
    tick(true);
  }

  function makeRow(key) {
    const row = document.createElement('div'), label = safe(pname(key));
    row.className = 'cad-item';
    row.dataset.cadKey = key;
    row.innerHTML =
      '<span class="cad-grip" aria-hidden="true" title="Drag to reorder"></span>'+
      '<label><input type="checkbox" data-cad-check aria-label="Include '+label+'">'+
      '<span class="cad-index" aria-hidden="true"></span><img alt="" draggable="false"><span>'+label+'</span></label>'+
      '<div class="cad-adjust"><input data-cad-length type="number" min="1" max="1440" step="1" inputmode="numeric" aria-label="Minutes for '+label+'" title="Leave blank to use the default"><small>min</small></div>'+
      ['up','down'].map((dir, idx) => '<button class="icon" type="button" data-cad-dir="'+(idx?1:-1)+'" aria-label="Move '+label+(idx?' later':' earlier')+'">'+ico(dir)+'</button>').join('');
    const live = document.querySelector('[data-profile="'+CSS.escape(key)+'"] img');
    row.querySelector('img').src = live?.src || 'data:image/png;base64,'+D.thumbs[key];
    const n = row.querySelector('[data-cad-length]');
    n.value = draft.durations[key] ?? '';
    return row;
  }
  function refresh() {
    const count = draft.order.length, fixed = count === 1;
    const shared = $('cad-default');
    shared.disabled = false;
    draft.minutes = shared.valueAsNumber;
    let valid = shared.validity.valid;
    for (const key of draft.order) {
      const n = rows.get(key).querySelector('[data-cad-length]');
      n.placeholder = shared.value || '–';
      n.disabled = fixed;
      if (n.value === '') delete draft.durations[key];
      else draft.durations[key] = n.valueAsNumber;
      if (!n.validity.valid) valid = false;
    }
    $('cad-length').textContent = valid ? summary(draft) : 'Use whole minutes from 1 to 1440';
    $('cad-length').classList.toggle('cad-invalid', !count || !valid);
    $('cad-speed').hidden = fixed;
    $('cad-save').disabled = $('cad-start').disabled = !count || !valid;
    $('cad-start').innerHTML = ico('play')+(fixed ? 'Save & show' : 'Save & play');
    $('cad-help').textContent = fixed ? 'One dashboard stays on screen. Add another to rotate.' : 'Runs from the top and repeats. Leave minutes blank for the default. Uncheck to pause.';
    $('cad-all').disabled = count === keys.length;
    $('cad-none').disabled = !count;
  }
  function arrange(focus, selector) {
    const list = $('cad-list'), oldScroll = list.scrollTop;
    const sequence = [...draft.order, ...keys.filter(k => !draft.order.includes(k))];
    for (const [i,key] of sequence.entries()) {
      const row = rows.get(key), active = i < draft.order.length;
      row.classList.toggle('cad-active', active);
      row.draggable = active && draft.order.length > 1;
      row.querySelector('[data-cad-check]').checked = active;
      row.querySelector('.cad-index').textContent = active ? String(i+1).padStart(2,'0') : '';
      row.querySelector('.cad-adjust').hidden = !active || draft.order.length === 1;
      row.querySelector('[data-cad-length]').disabled = !active;
      row.querySelectorAll('button').forEach(b => {
        b.hidden = !active || draft.order.length === 1;
        const target = i+Number(b.dataset.cadDir);
        b.disabled = target < 0 || target >= draft.order.length;
      });
      list.append(row);
    }
    list.scrollTop = oldScroll;
    refresh();
    if (focus) {
      const row = rows.get(focus);
      const el = row.querySelector(selector);
      (el.disabled ? row.querySelector('[data-cad-check]') : el).focus({preventScroll:true});
      row.scrollIntoView({block:'nearest'});
    }
  }
  function move(key, to) {
    const from = draft.order.indexOf(key);
    if (from < 0 || to < 0 || to >= draft.order.length) return;
    draft.order.splice(from,1);
    draft.order.splice(to,0,key);
    arrange(key,'[data-cad-dir="'+(from < to ? 1 : -1)+'"]');
    $('cad-announcement').textContent = pname(key)+' moved to position '+(to+1)+' of '+draft.order.length;
  }
  function commitDraft(play) {
    if (!draft.order.length || !dialog.querySelector('form').reportValidity()) return;
    stop();
    state.order = draft.order.slice();
    if (inRange(draft.minutes)) state.minutes = draft.minutes;
    state.durations = Object.fromEntries(Object.entries(draft.durations).filter(([,n]) => inRange(n)));
    fastMode = $('cad-fast').checked;
    state.quickPreview = fastMode;
    save();
    dialog.close();
    if (play) startPlay(fastMode);
    else {
      railState();
      overlay();
      toast('Order and timing saved for '+activeProfile().label+'.');
    }
  }
  function openRotation() {
    draft = {order:state.order.slice(), minutes:state.minutes, durations:{}};
    for (const k of keys) if (inRange(state.durations?.[k])) draft.durations[k] = state.durations[k];
    dialog.setAttribute('aria-labelledby','cad-title');
    dialog.innerHTML =
      '<form><div class="cad-top"><div class="cad-heading"><h2 id="cad-title">'+ico('repeat')+' '+safe(activeProfile().label)+' · Order &amp; timing</h2>'+
      '<button class="icon" type="button" data-cad="close" aria-label="Cancel">'+ico('close')+'</button></div>'+
      '<div class="cad-setting"><label>Default <input type="number" min="1" max="1440" inputmode="numeric" required id="cad-default" aria-label="Default minutes per dashboard">min</label>'+
      '<strong id="cad-length" role="status"></strong></div>'+
      '<p id="cad-help"></p><div class="cad-select"><b>Play order</b><button type="button" data-cad="all" id="cad-all">Select all</button>'+
      '<button type="button" data-cad="none" id="cad-none">Clear</button></div></div>'+
      '<div id="cad-list" role="group" aria-label="Dashboards in playback order"></div><span class="cad-sr" role="status" id="cad-announcement"></span>'+
      '<div class="cad-bottom"><div id="cad-speed" role="group" aria-label="Preview speed">'+
      '<label><input type="radio" name="cad-speed" id="cad-fast">Preview · 5s each</label>'+
      '<label><input type="radio" name="cad-speed" id="cad-real">Saved timing</label></div>'+
      '<div class="cad-buttons"><button class="bordered" id="cad-save" type="submit">Save</button>'+
      '<button class="primary" id="cad-start" type="button" data-cad="start"></button></div></div></form>';
    $('cad-default').value = draft.minutes;
    $(fastMode ? 'cad-fast' : 'cad-real').checked = true;
    rows = new Map(keys.map(key => [key, makeRow(key)]));
    arrange();
    dialog.showModal();
  }
  const rowOf = el => el.closest('.cad-item');
  dialog.addEventListener('submit', e => {e.preventDefault();commitDraft(false)});
  dialog.addEventListener('input', e => {if (e.target.type === 'number') refresh()});
  dialog.addEventListener('change', e => {
    if (!e.target.hasAttribute('data-cad-check')) return;
    const key = rowOf(e.target).dataset.cadKey;
    if (e.target.checked) {
      draft.order.push(key);
      arrange(key,'[data-cad-check]');
    } else {
      const index = draft.order.indexOf(key);
      draft.order = draft.order.filter(k => k !== key);
      arrange(draft.order[index] || draft.order.at(-1) || key,'[data-cad-check]');
    }
  });
  dialog.addEventListener('click', e => {
    const btn = e.target.closest('button');
    if (!btn || btn.disabled) return;
    if (btn.dataset.cadDir) {
      const key = rowOf(btn).dataset.cadKey;
      return move(key,draft.order.indexOf(key)+Number(btn.dataset.cadDir));
    }
    switch (btn.dataset.cad) {
      case 'all': draft.order.push(...keys.filter(k => !draft.order.includes(k)));arrange();$('cad-list').scrollTop=0;break;
      case 'none': draft.order=[];arrange();$('cad-list').scrollTop=0;break;
      case 'close': dialog.close();break;
      case 'start': commitDraft(true);break;
    }
  });
  function clearDrop() {
    for (const row of rows.values()) row.classList.remove('cad-before','cad-after');
  }
  dialog.addEventListener('dragstart', e => {
    const row = rowOf(e.target);
    if (!row?.draggable) { e.preventDefault(); return; }
    dragging = row.dataset.cadKey;
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain',dragging);
    row.classList.add('cad-drag');
  });
  dialog.addEventListener('dragover', e => {
    if (!dragging) return;
    const row = rowOf(e.target);
    clearDrop();
    if (!row?.draggable) return;
    e.preventDefault();
    const from = draft.order.indexOf(dragging), to = draft.order.indexOf(row.dataset.cadKey);
    if (from !== to) row.classList.add(from < to ? 'cad-after' : 'cad-before');
  });
  dialog.addEventListener('drop', e => {
    const row = rowOf(e.target);
    if (!dragging || !row?.draggable) return;
    e.preventDefault();
    const key = dragging;
    clearDrop();
    rows.get(key).classList.remove('cad-drag');
    dragging = null;
    move(key,draft.order.indexOf(row.dataset.cadKey));
  });
  dialog.addEventListener('dragend', () => {
    clearDrop();
    rows.get(dragging)?.classList.remove('cad-drag');
    dragging = null;
  });
  return {openRotation, startPlay, stop, updatePlayLabel};
})();

// Appearance lives alongside the layouts, so a multi-profile edit can be undone in one step.
function storeHistory(){
 history.push(snapshot());if(history.length>80)history.shift();future=[]
}
let railVersion=0;
function setProfilePreview(k,canvas){
 const src=canvas.toDataURL();
 for(const img of document.querySelectorAll('[data-profile="'+k+'"] img,[data-cad-key="'+k+'"] img,[data-jump="'+k+'"] img')){img.src=src;img.dataset.received='1';img.style.visibility='visible'}
}
async function refreshRail(){
 if(onPi)return hubRail();
 const version=++railVersion;
 const frames=await Promise.all(keys.map(k=>compose(clone(state.layouts[k]),clone(sheet(k)))));
 if(version!==railVersion)return;
 keys.forEach((k,i)=>{if(k!==current)setProfilePreview(k,frames[i])})
}
function setAppearance(updates){
 storeHistory();
 for(const [k,page] of Object.entries(updates))state.appearances[k]=clone(page);
 examplesCache.clear();save();render();refreshRail()
}
function activePreset(s){return state.favourites.find(t=>t.id===s.preset)||getTheme(s.preset)}
function detailsFor(t){if(t.readout)return null;
 const minimum={prices:[6,4,'Price chart'],clock:[3,4,'Analogue dial'],forecast:[3,5,'Forecast graph'],car:[3,4,'Car illustration'],battery:[7,4,'Battery gauge'],lab:[7,6,'Server drawings'],services:[9,2,'Service charts'],github:[7,5,'Repository details'],energy:[3,4,'Energy breakdown'],ev:[3,3,'Charge meter'],printer1:[9,5,'Printer drawing'],printer2:[9,5,'Printer drawing']};
 Object.assign(minimum,{grove:[9,5,'Full tree'],orbit:[9,5,'Full orbit map'],'calendar-month':[5,5,'Larger calendar'],house:[5,5,'Larger house drawing'],agenda:[5,5,'Four events'],'next-event':[3,4,'Countdown']});
 const d=minimum[t.kind];if(!d||t.w>=d[0]&&t.h>=d[1])return null;
 return {w:d[0],h:d[1],label:d[2]}
}
function showSizing(){
 const d=detailsFor(sel()),button=$('detailAdvice');
 button.hidden=!d;
 if(d){
  button.textContent=d.label+' needs '+d.w+' × '+d.h+' or larger';
  button.title='See which tiles have enough space';
 }
}
$('detailAdvice').onclick=()=>{
 const d=detailsFor(sel());if(!d)return;
 const possible=tiles().map((t,i)=>i!==index&&t.w>=d.w&&t.h>=d.h?i:-1).filter(i=>i>=0);
 if(!possible.length){
  if(panel!=='size')openPanel('size');
  $('drawerTitle').textContent=d.label+' needs '+d.w+' × '+d.h;
  return
 }
 if(panel!=='swap')openPanel('swap');
 $('drawerTitle').textContent='Swap to show '+d.label.toLowerCase();
 for(const b of $$('[data-to]'))b.hidden=!possible.includes(Number(b.dataset.to));
};
function showStyling(){
 showSizing();
 const a=sheet(),theme=activePreset(a.base);
 $('stylesBtn').title='Themes and style guide · '+theme.name+((a.base.custom||Object.keys(a.parts).length)?' (customized)':'');
 $('themeWord').textContent=theme.name+(a.base.custom?' · Edited':'');
 $('partBtn').classList.toggle('customized',!!a.parts[index]);
 $('partBtn').title='Style '+name(sel())+(a.parts[index]?' · Customized':'')
}
const ST=$('styler');
let stTab='themes',stIndex=0,stDraft,stBefore=false,stToken=0,stThumbToken=0,stEdited=false;
const values=(s,defaults=BASE)=>Object.fromEntries(Object.keys(defaults).map(k=>[k,s[k]??defaults[k]]));
const styleEqual=(a,b)=>JSON.stringify(values(a))===JSON.stringify(values(b));
const stScope=()=>$('stScope').value;
const sampleStyle=()=>stScope()==='part'?partStyle(sheet(),stIndex):{...sheet().base};
const stEntry=()=>activePreset(stDraft);
function partAppliedText(){
 const targets=stTargets();
 if(stScope()==='part')return name(sel())+(styleInherit?' follows the dashboard style':' now uses '+styleName(stDraft));
 return styleName(stDraft)+' applied to '+(targets.length===1?pname(targets[0]):targets.length+' dashboards')
}
function stPage(style,k=current){
 if(stScope()!=='part')return {base:{...style},parts:clone(sheet(k).parts)};
 const m=clone(sheet(k));
 if(styleInherit&&style===stDraft)delete m.parts[stIndex];else m.parts[stIndex]={...style};
 return m
}
function openStyles(one=false){
 if(playing){stop();overlay()}
 styleInherit=false;chosenBoards=[];stSampleKey='';$('stModeNote').setAttribute('aria-pressed','true');stIndex=index;scopeOptions(one?'part':'profile');stEdited=false;
 stDraft=sampleStyle();stBefore=false;
 ST.showModal();setStTab('themes');$('stGallery').scrollTop=0;$('stProps').scrollTop=0
}
function setStTab(tab){
 stTab=tab;ST.dataset.view=tab;
 $$('#stTabs button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.sttab===tab)));
 $('stDescription').hidden=tab==='controls';$('stForm').hidden=tab!=='controls';
 $('stProps').scrollTop=0;
 $('stScope').disabled=tab==='guide';
 $('stGalleryTitle').textContent=tab==='guide'?'Curated examples':'Theme library';
 $('stGalleryLabel').textContent=tab==='guide'?'Choose a study':'Your layout in each style';
 if(tab==='controls')buildControls();
 stBefore=false;drawStudio();buildGallery()
}
function styleOptions(){
 return [...THEMES,...(stTab==='guide'?[]:state.favourites)]
}
async function buildGallery(){
 const g=$('stGallery'),version=++stThumbToken;
 const was=g.scrollTop;g.replaceChildren();
 const list=styleOptions();
 $('stGalleryTitle').textContent=(stTab==='guide'?'Curated examples':'Styles')+' · '+list.length;
 $('stGalleryLabel').textContent='Scroll for more ↓';
 for(const item of list){
  const card=document.createElement('button');
  card.dataset.theme=item.id;
  const example=D.profiles[item.example];
  const title=stTab==='guide'?example.label:item.name;
  card.setAttribute('aria-label',title+' · '+(stTab==='guide'?item.name:FAMILIES[item.style.font]));
  card.innerHTML='<span class="st-mini"><canvas width="560" height="198" aria-hidden="true"></canvas></span><span class="st-card-label"><b>'+safe(title)+'</b><span>'+safe(stTab==='guide'?item.name:FAMILIES[item.style.font])+'</span>'+ico('check')+'</span>';
  card.setAttribute('aria-pressed',String(stDraft.preset===item.id));g.append(card)
 }
 g.scrollTop=was;
 const guide=stTab==='guide';
 for(const [i,item] of list.entries()){
  if(version!==stThumbToken||!ST.open)return;
  const c=g.children[i].querySelector('canvas');
  const board=guide?D.profiles[item.example].tiles:state.layouts[stSample()];
  const single=!guide&&stScope()==='part';const copy=await compose(board,guide?{base:item.style,parts:{}}:stPage(item.style,stSample()),{tilesOnly:single,original:$('stModeNote').getAttribute('aria-pressed')!=='true'});
  if(version!==stThumbToken||!ST.open)return;
  const ctx=c.getContext('2d');ctx.imageSmoothingQuality='high';
  if(single){
   const t=board[stIndex],x=xpx(t.x),y=t.y*60,w=xpx(t.x+t.w)-x,h=t.h*60;
   const scale=Math.min(484/w,272/h);
   c.width=484;c.height=272;
   ctx.fillStyle='#f1f5f2';ctx.fillRect(0,0,484,272);
   ctx.drawImage(copy,x,y,w,h,(484-w*scale)/2,(272-h*scale)/2,w*scale,h*scale)
  }else ctx.drawImage(copy,0,0,c.width,c.height);
  if(i%3===2)await new Promise(r=>requestAnimationFrame(r))
 }
}
function stPick(item){
 stDraft={...item.style};styleInherit=false;stEdited=true;stBefore=false;
 if(stTab==='controls')buildControls();
 $('stProps').scrollTop=0;
 drawStudio()
}
$('stGallery').onclick=e=>{
 const b=e.target.closest('[data-theme]');if(!b)return;
 const item=styleOptions().find(t=>t.id===b.dataset.theme);
 if(item)stPick(item)
};
function styleDetails(entry,guide){
 const themeGuide={daylight:'Rounded type and wave dividers. Open Daylight for the sun and moon over the lake.',dashboard:'Compact numerals and ruled columns. Open Detail view for sixteen readings.',grove:'Leaf dividers, serif numbers and dotted meters. Open the Grove dashboard for the temperature tree.',orbit:'Star dividers, uppercase labels and slim meters. Open the Orbit dashboard for the moving satellites.'};
 const s=guide?entry.style:stDraft;
 const example=exampleName(entry.example);
 const css=(id,weight)=>'font-family:&quot;'+FAMILIES[id]+'&quot;,sans-serif;font-weight:'+weight;
 const yes=state.favourites.some(f=>f.id===entry.id);
 $('stDescription').innerHTML=
  '<div class="st-kicker">'+safe(guide?'Style guide  /  '+example:entry.tag||'Saved style')+'</div>'+
  '<h3 class="st-name" style="'+css(s.font,700)+'">'+safe(entry.name)+'</h3>'+
  '<div class="st-sample"><div style="'+css(s.label,700)+'">'+(s.caps?'LIVING ROOM':'Living room')+'</div><strong style="'+css(s.font,s.weight)+'">22.9°C</strong>'+
  '<div style="'+css(s.body,400)+'">Bedroom &nbsp; 21.0°C</div></div>'+
  '<p>'+safe((!guide&&themeGuide[entry.id])||entry.why||'Use this saved combination on another tile or across multiple dashboards.')+'</p>'+
  (guide?'<h4>Layout notes</h4><p>'+safe(entry.tip)+'</p>':'')+
  '<dl>'+[['Readings',FAMILIES[s.font]],['Labels',FAMILIES[s.label]],['Details',FAMILIES[s.body]],['Columns',LINES[s.vertical]],['Rows',LINES[s.horizontal]],['Meters',BARS[s.progress]]].map(([k,v])=>'<div><dt>'+k+'</dt><dd>'+safe(v)+'</dd></div>').join('')+'</dl>'+
  (guide?'':'<button class="bordered" id="stMore">'+ico('sliders')+'Customize this style</button>')+
  (yes?'<button id="stDelete" class="danger">Remove saved theme</button>':'')
}
$('stGo').onclick=()=>{ST.close();browseExamples(false,exampleName($('stGo').dataset.layout))};
$('stDescription').onclick=e=>{
 if(e.target.closest('#stMore'))return setStTab('controls');
 if(e.target.closest('#stDelete')){
  const b=$('stDelete');
  if(b.textContent!=='Confirm removal'){b.textContent='Confirm removal';return}
  const id=stDraft.preset;
  state.favourites=state.favourites.filter(t=>t.id!==id);
  for(const sh of Object.values(state.appearances))for(const a of [sh.base,...Object.values(sh.parts)])if(a.preset===id){a.preset='studio';a.custom=true}
  stDraft.preset='studio';stDraft.custom=true;save();showStyling();buildGallery();drawStudio()
 }
};
async function drawStudio(){
 const v=++stToken,guide=stTab==='guide',part=stScope()==='part',item=guide?getTheme(stDraft.preset):stEntry();
 const sheetDraft=stPage(stDraft,stSample()),live=sheet(stSample()),edited=stEdited||['rotation','all','subset'].includes(stScope());
 const k=guide?item.example:stSample();
 const jump=$('stGo');
 jump.hidden=!guide||stBefore||!['orbit','grove','daylight','dashboard'].includes(item.id)||current===item.example;
 if(!jump.hidden){
  jump.dataset.layout=item.example;
  jump.textContent='View '+exampleName(item.example)+' example';
 }
 const list=guide?D.profiles[k].tiles:state.layouts[k];
 const view=guide?{base:item.style,parts:{}}:stBefore?live:!edited&&!part&&Object.keys(live.parts).length?live:sheetDraft;
 const change=stTargets().some(key=>JSON.stringify(sheet(key))!==JSON.stringify(stPage(stDraft,key)));
 const mixed=stTargets().some(k=>Object.keys(sheet(k).parts).length>0);
 $('stApply').disabled=!guide&&(!change||!edited);
 $('stCompare').hidden=guide;$('stCompare').setAttribute('aria-pressed',String(stBefore));
 $('stCompare').innerHTML=ico('compare')+(stBefore?'Show changes':'Before');
 scopeFeedback(guide,part,item,k,mixed);
 if(stTab!=='controls')styleDetails(item,guide);
 $$('#stGallery [data-theme]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.theme===item.id)));
 $('stHits').replaceChildren();
 if(part&&!guide&&!stBefore)list.forEach((t,i)=>{
  const btn=document.createElement('button');btn.dataset.which=String(i);btn.setAttribute('aria-label','Style '+name(t));btn.title='Style '+name(t);btn.setAttribute('aria-pressed',String(part&&i===stIndex));Object.assign(btn.style,pos(t));$('stHits').append(btn)
 });
 const original=$('stModeNote').getAttribute('aria-pressed')!=='true';
 const forced=paperMode(state.displayAll);
 $('stModeNote').hidden=forced==='theme';
 $('stModeNote').textContent=original?'Ignoring global mode · Restore preview':'Global '+getModeLabel(forced).toLowerCase()+' mode · Preview without it';
 const raw=document.createElement('canvas');let frame;
 if(onPi&&!guide){
   await new Promise(resolve=>setTimeout(resolve,170));if(v!==stToken)return;
   const project=deviceProject();project.appearances[k]=view;
   if(original)project.displayAll.mode='theme';
   try{frame=await hubPreview(k,0,project)}catch(e){$('stStatus').textContent=e.message;return}
   raw.width=1360;raw.height=480;raw.getContext('2d').drawImage(frame,0,0)
 }else frame=await compose(list,view,{original,beforeSeams:part?raw:null});
 if(v!==stToken||!ST.open)return;
 $('stPreview').getContext('2d').drawImage(frame,0,0);
 if(part&&!guide){
  const t=list[stIndex],w=xpx(t.x+t.w)-xpx(t.x),h=t.h*60;
  const crop=$('stCrop');crop.width=w;crop.height=h;crop.getContext('2d').drawImage(raw,xpx(t.x),t.y*60,w,h,0,0,w,h)
 }
 $('stCrop').hidden=!part||guide
}
$('stHits').onclick=e=>{
 const b=e.target.closest('[data-which]');if(!b)return;
 stIndex=Number(b.dataset.which);scopeOptions('part');changeScope()
};
function changeScope(){
 stBefore=false;styleInherit=false;
 if(!stEdited)stDraft=sampleStyle();
 if(stTab==='controls')buildControls();
 drawStudio();buildGallery()
}
$('stScope').onchange=changeScope;
$('stTabs').onclick=e=>{const el=e.target.closest('[data-sttab]');if(el)setStTab(el.dataset.sttab)};
$('stClose').onclick=$('stCancel').onclick=()=>ST.close();
$('stCompare').onclick=()=>{stBefore=!stBefore;drawStudio()};
$('stApply').onclick=()=>{
 if(stTab==='guide'){
  stDraft={...getTheme(stDraft.preset).style};styleInherit=false;stEdited=true;return setStTab('themes')
 }
 const changes=Object.fromEntries(stTargets().map(k=>[k,stPage(stDraft,k)]));
 if(stScope()==='part')index=stIndex;
 ST.close();setAppearance(changes);
 toast((partAppliedText())+' · Undo available')
};
const selectControl=(key,label,choices)=>'<label class="st-select"><span>'+label+'</span><select data-setting="'+key+'">'+Object.entries(choices).map(([id,n])=>'<option value="'+id+'" '+(String(stDraft[key])===id?'selected':'')+'>'+safe(n)+'</option>').join('')+'</select></label>';
const rangeControl=(key,label,min,max,unit,step=1)=>'<label class="st-range"><span>'+label+'</span><output>'+stDraft[key]+unit+'</output><input data-setting="'+key+'" data-unit="'+unit+'" type="range" min="'+min+'" max="'+max+'" step="'+step+'" value="'+stDraft[key]+'"></label>';
function buildControls(){
 const s=stDraft,part=stScope()==='part';
 $('stFavourite').value='';$('stFeedback').textContent='';
 $('stFields').innerHTML=
  (part&&sheet().parts[stIndex]&&!styleInherit?'<button class="bordered" id="stInherit">Use dashboard style</button>':'')+
  '<div class="st-section"><h4>Typography</h4>'+
  selectControl('font','Readings',FAMILIES)+selectControl('label','Labels',FAMILIES)+selectControl('body','Details',FAMILIES)+
  selectControl('weight','Weight',{400:'Regular',600:'Semibold',700:'Bold'})+
  rangeControl('scale','Value size',75,110,'%',1)+
  '<label class="st-check"><input type="checkbox" data-setting="caps" '+(s.caps?'checked':'')+'>Uppercase labels</label></div>'+
  '<div class="st-section"><h4>Separators</h4><div id="stPatterns" aria-label="Set both row and column separators">'+Object.keys(LINES).map(k=>'<button data-pattern="'+k+'" title="'+LINES[k]+'" aria-pressed="'+(s.horizontal===k&&s.vertical===k)+'"><canvas width="112" height="28"></canvas>'+LINES[k]+'</button>').join('')+'</div>'+
  selectControl('vertical','Columns',LINES)+selectControl('horizontal','Rows',LINES)+selectControl('internal','Inside tiles',LINES)+
  rangeControl('stroke','Line weight',1,5,' px')+'</div>'+
  '<div class="st-section"><h4>Components</h4>'+
  selectControl('mode','Paper',{paper:'Light',night:'Dark',lead:'Dark first tile',alternate:'Alternating'})+
  selectControl('border','Frames',{none:'None',square:'Square',round:'Rounded',corners:'Corners',double:'Double'})+
  selectControl('headers','Headings',{plain:'Plain',tag:'Black label',underline:'Underline'})+
  selectControl('icons','Header icons',{auto:'As configured',on:'Show',off:'Hide'})+
  selectControl('progress','Meters',BARS)+rangeControl('inset','Extra padding',0,14,' px')+'</div>';
 for(const el of $$('#stPatterns [data-pattern]')){
  const ctx=el.querySelector('canvas').getContext('2d');line(ctx,el.dataset.pattern,4,14,108,14,3)
 }
}
function flagStyles(){
 stDraft.custom=!styleEqual(stDraft,stEntry().style);
 styleInherit=false;stEdited=true;stBefore=false;$('stFeedback').textContent='';
 $$('#stPatterns [data-pattern]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.pattern===stDraft.vertical&&e.dataset.pattern===stDraft.horizontal)));
 drawStudio()
}
$('stFields').oninput=e=>{
 const el=e.target,k=el.dataset.setting;if(!k)return;
 stDraft[k]=el.type==='checkbox'?el.checked:typeof BASE[k]==='number'?Number(el.value):el.value;
 if(el.type==='range')el.previousElementSibling.textContent=el.value+el.dataset.unit;
 flagStyles()
};
$('stFields').onclick=e=>{
 const b=e.target.closest('[data-pattern]');
 if(b){
  stDraft.vertical=stDraft.horizontal=b.dataset.pattern;
  for(const id of ['vertical','horizontal'])$('stFields').querySelector('[data-setting="'+id+'"]').value=b.dataset.pattern;
  flagStyles()
 }else if(e.target.closest('#stInherit')){
  useBase()
 }
};
$('stReset').onclick=()=>{stDraft={...stEntry().style};stBefore=false;styleInherit=false;stEdited=true;buildControls();drawStudio()};
$('stKeep').onsubmit=e=>{
 e.preventDefault();const title=$('stFavourite').value.trim();
 if(!title)return;
 if(styleOptions().some(v=>caseSort(v.name)===caseSort(title))){$('stFeedback').textContent='Choose a unique theme name.';return}
 const id='style-'+Date.now(),style={...stDraft,preset:id,custom:false};
 state.favourites.unshift({id,name:title,style,example:current});
 stDraft={...style};styleInherit=false;stEdited=true;stBefore=false;
 save();buildGallery();drawStudio();$('stFeedback').textContent='Saved to your style library.';$('stFavourite').value=''
};
$('stylesBtn').onclick=()=>openStyles();
$('partBtn').onclick=()=>openStyles(true);
$('studioIcon').innerHTML=ico('styles');
 $('stModeNote').onclick=e=>{const b=e.currentTarget;b.setAttribute('aria-pressed',String(b.getAttribute('aria-pressed')!=='true'));drawStudio();buildGallery()};

// Empty regions are transient editor controls. Only the user's chosen widget is saved.
const {showGaps,gapDestination,suggestAt}=(()=>{
 const targets=$('gaps'),tray=$('suggestions');
 let identity='',areas=[],focus=null,activeIndex=-1,opened=false,prior=[],lastProfile='',lastView='',bundle=[];
 const profileKinds={
  'at-home':'live-clock weather grid-dial room ev print-duo charge-ring grid air sensor temperature-gap forecast next-event prices',
  'energy-window':'energy prices grid-dial grid charge-ring car ev weather range live-clock',
  'indoor-climate':'grove temperature-gap rooms room air weather sensor forecast grid',
  'hour-by-hour':'forecast weather temperature-gap room live-clock departure air',
  'print-bench':'print-duo printer1 printer2 sensor grid-dial grid air live-clock print-status',
  departure:'battery car charge-ring ev range departure weather live-clock next-event',
  'after-dark':'night room air live-clock day-progress weather rooms',
  'daily-brief':'calendar-month next-event day-progress date agenda weather departure range live-clock',
  'home-lab':'lab services sensor grid github codex live-clock',
  'code-desk':'github codex services lab next-event live-clock',
  grove:'grove temperature-gap air grid-dial grid forecast live-clock rooms',
  daylight:'sky-clock weather rooms air grid grid-dial next-event',
  dashboard:'ev room grid-dial air weather forecast next-event',
  orbit:'orbit grid-dial grid range live-clock day-progress forecast next-event'
 };
 const dimensions={
  'sky-clock':[5,3],'live-clock':[3,2],clock:[4,5],digital:[3,2],weather:[4,2],forecast:[6,3],night:[6,4],
  grid:[3,2],energy:[5,4],prices:[6,4],room:[3,2],house:[6,5],rooms:[4,3],air:[4,2],
  ev:[4,3],car:[6,4],battery:[7,4],range:[4,2],departure:[5,2],
  'print-status':[8,2],printer1:[5,3],printer2:[5,3],lab:[6,4],services:[6,4],
  github:[7,5],codex:[6,3],date:[8,2],'next-event':[5,3],agenda:[6,4],sensor:[3,2],
  grove:[9,5],orbit:[9,5],'calendar-month':[5,5],'day-progress':[5,2],'temperature-gap':[4,2],
  'print-duo':[5,3],'charge-ring':[4,4],'grid-dial':[4,4]
 };
 const signals={
  'sky-clock':'time date daylight',clock:'time date',digital:'time date','live-clock':'time date',night:'time date bedroom',date:'time date','day-progress':'time date progress',
  weather:'weather',forecast:'forecast',grid:'power',energy:'power cost',prices:'prices',
  room:'living',rooms:'living bedroom',house:'home',air:'air',grove:'living bedroom workshop outdoor',
  ev:'charge range',car:'cable',battery:'charge range',range:'range',departure:'weather range',
  'print-status':'job1 job2',printer1:'job1',printer2:'job2',sensor:'workshop',orbit:'charge job1 job2',
  'print-duo':'job1 job2','grid-dial':'power','charge-ring':'charge'
 };
 const parts=k=>(signals[k]||k).split(' ');
 const scoreArea=(a,b)=>a.y-b.y||a.x-b.x;
 // A small grid partitioner avoids advertising narrow slivers or two overlapping targets.
 // Maximize the covered cells first, then prefer fewer and more balanced rectangles.
 function emptyBoxes(list){
  const prefix=Array.from({length:9},()=>new Uint16Array(25));
  for(const t of list)for(let y=t.y;y<t.y+t.h;y++)prefix[y+1].fill(1,t.x+1,t.x+1+t.w);
  for(let y=1;y<=8;y++)for(let x=1;x<=24;x++)prefix[y][x]+=prefix[y-1][x]+prefix[y][x-1]-prefix[y-1][x-1];
  const empty={value:0,boxes:[]},memo=new Map();
  function cut(l,t,r,b){
   const w=r-l,h=b-t;
   if(w<3||h<2)return empty;
   const count=prefix[b][r]-prefix[t][r]-prefix[b][l]+prefix[t][l];
   if(count>w*h-6)return empty;
   const id=((l*9+t)*25+r)*9+b;
   if(memo.has(id))return memo.get(id);
   if(!count){
    const whole={value:w*h*1000-10-Math.min(5,Math.abs(Math.log(w/h/1.75))),boxes:[{x:l,y:t,w,h}]};
    memo.set(id,whole);return whole
   }
   let best=empty;
   function pair(a,b){
    const value=a.value+b.value;
    if(value>best.value)best={value,boxes:a.boxes.concat(b.boxes)}
   }
   for(let y=t+1;y<b;y++)pair(cut(l,t,r,y),cut(l,y,r,b));
   for(let x=l+1;x<r;x++)pair(cut(l,t,x,b),cut(x,t,r,b));
   memo.set(id,best);return best
  }
  return cut(0,0,24,8).boxes.slice().sort(scoreArea)
 }
 function fitChoices(a,other=[]){
  const fieldSignal={grid:'power',watts:'power',outside:'weather',co2:'air',dayPct:'progress',p1pct:'job1',p2pct:'job2'};
  const list=tiles(),used=new Set(list.flatMap(t=>validReadout(t.readout)?t.readout.items.map(i=>fieldSignal[i.key]||i.key):parts(t.kind))),existing=new Set(list.filter(t=>!t.readout).map(t=>t.kind));
  other.forEach(kind=>{existing.add(kind);parts(kind).forEach(s=>used.add(s))});
  const origin=state.copies?.[current]?.origin||current;
  const preferred=(profileKinds[origin]||profileKinds[sheet().base.preset]||profileKinds['at-home']).split(' ');
  const groups=new Set(list.map(t=>D.widgets[t.kind]?.group)),w=a.w,h=a.h,ratio=w/h;
  const ranked=[];
  for(const [kind,[minW,minH]] of Object.entries(dimensions)){
   if(existing.has(kind)||!D.widgets[kind]||w<minW||h<minH)continue;
   const def=D.widgets[kind],readings=parts(kind);
   const reused=readings.filter(s=>used.has(s)).length;
   if(reused===readings.length||other.length&&reused)continue;
   const rank=preferred.indexOf(kind);
   const score=(rank===-1?0:Math.max(2,16-1.6*rank))+(groups.has(def.group)?2:0)
     + (w>=9&&h>=5&&['grove','orbit','forecast','prices','lab','battery'].includes(kind)?8:0)
     + (h===2&&w>=11&&['date','print-status','departure'].includes(kind)?18:0)
     + (h<4&&['sensor','live-clock','room','grid','range','weather','air','day-progress','temperature-gap','print-duo'].includes(kind)?6:0)
     + (w>=4&&h>=4&&ratio>=.67&&ratio<=1.5&&['calendar-month','charge-ring','grid-dial'].includes(kind)?5:0)
     + (kind==='live-clock'?3.5:0)
     - (3.8*Math.abs(Math.log(ratio/((def.w||minW)/(def.h||minH))))+1.4*Math.abs(Math.log(w*h/((def.w||minW)*(def.h||minH)))))-reused*9;
   ranked.push({kind,score})
  }
  const picked=[],seen=new Set();
  for(const {kind} of ranked.sort((a,b)=>b.score-a.score)){
   const keys=parts(kind);if(keys.every(key=>seen.has(key)))continue;
   keys.forEach(key=>seen.add(key));picked.push(kind);if(picked.length===5)break
  }
  return picked
 }
 // Very wide or tall strips can make a single value tiny. Offer a one-step,
 // undoable arrangement of two or three non-duplicate readings instead.
 function splitStrip(a){
  const wide=a.w>=10&&a.w/a.h>=3.5,tall=a.h>=6&&a.w/a.h<=.84;
  if(!wide&&!tall)return [];
  const total=wide?a.w:a.h;
  for(let n=(wide?total>=15:total>=8)?3:2;n>=2;n--){
   let list=[];
   for(let i=0;i<n;i++){
    const start=Math.round(total*i/n),extent=Math.round(total*(i+1)/n)-start;
    const box=wide?{...a,x:a.x+start,w:extent}:{...a,y:a.y+start,h:extent};
    const kind=fitChoices(box,list.map(t=>t.kind))[0];
    if(!kind)break;
    list.push({...box,kind})
   }
   if(list.length===n&&valid([...tiles(),...list]))return list
  }
  return []
 }
 function splitCard(cards,a){
  const b=document.createElement('button'),samples=document.createElement('span'),caption=document.createElement('span');
  b.type='button';b.dataset.gapSplit='';b.className='gap-card gap-mix';
  b.title='Add '+bundle.map(t=>D.widgets[t.kind].label).join(' + ');
  b.setAttribute('aria-label',b.title);
  samples.className='gap-samples';samples.style.gridTemplateColumns='repeat('+bundle.length+',minmax(0,1fr))';
  b.append(samples,caption);cards.append(b);
  for(const [i,t] of bundle.entries()){
   const img=document.createElement('img');img.alt='';img.draggable=false;
   samples.append(img);
   previewTile({key:'gap-'+t.kind,tile:{kind:t.kind}},img,t,tiles().length+i)
  }
  caption.textContent='Split into '+bundle.length+' tiles';
  b.insertAdjacentHTML('beforeend',ico('plus'))
 }
 function onBoard(a){return a&&areas.includes(a)&&!preview&&lastProfile===current&&!tiles().some(t=>overlaps(t,a))}
 function gapDestination(point){
  if(!state.displayAll.showHints||preview||lastProfile!==current)return null;
  if(point){
   const a=areas.find(r=>inside(point,r));
   return onBoard(a)?a:null
  }
  return isLib()&&$('placement').value==='add'&&index===activeIndex&&onBoard(focus)?focus:null
 }
 function drawAreaButtons(){
  const fr=document.createDocumentFragment();
  areas.forEach((a,i)=>{
   const b=document.createElement('button');b.type='button';b.dataset.gap=i;
   b.setAttribute('aria-pressed',String(a===focus));b.setAttribute('aria-controls','suggestions');
   b.className='gap-spot';Object.assign(b.style,pos(a));
   b.title='Add a tile here · '+a.w+' × '+a.h;
   b.setAttribute('aria-label','Suggestions for '+a.w+' by '+a.h+' cells at column '+(a.x+1)+', row '+(a.y+1));
   b.innerHTML='<span class="gap-label">'+ico('plus')+'<span>'+a.w+' × '+a.h+'</span></span>';
   fr.append(b)
  });
  targets.replaceChildren(fr)
 }
 function updateTray(){
  targets.hidden=!state.displayAll.showHints||preview||panel==='swap'||!areas.length;
  tray.hidden=!!(!state.displayAll.showHints||preview||panel||!opened||!onBoard(focus));
  $('deck').classList.toggle('gap-choosing',!tray.hidden);
  for(const b of targets.querySelectorAll('[data-gap]'))b.setAttribute('aria-pressed',String(areas[+b.dataset.gap]===focus));
  if(tray.hidden){lastView='';return}
  const a=focus;
  const signature=JSON.stringify([identity,a,tiles().map(t=>t.kind),sheet().base,state.displayAll,state.readings,new Date().getMinutes()]);
  if(signature===lastView)return;
  lastView=signature;const kinds=fitChoices(a);
  tray.innerHTML='<div class="gap-header"><h3>'+(kinds.length?'Suggested for ':'Space for a tile · ')+a.w+' × '+a.h+'</h3>'+
   '<button type="button" class="gap-browse bordered">'+ico('replace')+'All widgets</button>'+
   '<button type="button" class="icon gap-hide" aria-label="Dismiss suggestions">'+ico('close')+'</button></div>'+
   '<div class="gap-cards"></div>';
  const cards=tray.querySelector('.gap-cards');cards.hidden=!kinds.length;
  bundle=splitStrip(a);
  if(bundle.length){splitCard(cards,a);kinds.length=Math.min(4,kinds.length)}
  for(const kind of kinds){
   const b=document.createElement('button'),img=document.createElement('img'),lab=document.createElement('span');
   b.type='button';b.dataset.suggest=kind;b.className='gap-card';
   const label=({sensor:'Workshop temperature',room:'Living room',printer1:'Printer 1',printer2:'Printer 2',ev:'Enyaq'})[kind]||D.widgets[kind].label;
   b.title='Add '+label+' to this space';b.setAttribute('aria-label',b.title);
   img.alt='';img.draggable=false;lab.textContent=label;
   b.append(img,lab);b.insertAdjacentHTML('beforeend',ico('plus'));cards.append(b);
   previewTile({key:'gap-'+kind,tile:{kind}},img,a,tiles().length)
  }
 }
 function showGaps(){
  const list=tiles(),next=JSON.stringify([current,list.map(rect)]);
  if(next!==identity){
   const unchangedProfile=lastProfile===current;
   areas=emptyBoxes(list);
   focus=null;opened=false;
   if(unchangedProfile&&!preview&&!panel&&areas.length){
    // Use the region that benefited most from this edit. Previously empty regions stay available too.
    let most=0;
    for(const a of areas){
     let freed=0;
     for(const t of prior)if(overlaps(a,t))freed+=(Math.min(a.x+a.w,t.x+t.w)-Math.max(a.x,t.x))*(Math.min(a.y+a.h,t.y+t.h)-Math.max(a.y,t.y));
     if(freed>most){most=freed;focus=a}
    }
    if(focus){opened=true;activeIndex=index}
   }
   identity=next;lastProfile=current;prior=list.map(rect);drawAreaButtons()
  }
  if(preview||activeIndex!==index||panel&&!isLib()||isLib()&&$('placement').value!=='add'){
   focus=null;opened=false
  }
  if(panel)opened=false;
  if(!opened&&!isLib())focus=null;
  updateTray()
 }
 function dismiss(){
  const b=targets.querySelector('[aria-pressed=true]');focus=null;opened=false;updateTray();return b
 }
 function suggestAt(x,y,keyboard=false){
  const a=areas.find(box=>inside({x,y},box));
  if(!onBoard(a))return false;
  if(panel)openPanel('');
  focus=a;activeIndex=index;opened=true;updateTray();
  if(keyboard)(tray.querySelector('.gap-card')||tray.querySelector('.gap-browse'))?.focus({preventScroll:true});
  if(!tray.hidden&&tray.getBoundingClientRect().bottom>innerHeight)tray.scrollIntoView({block:'nearest'});
  return true
 }
 targets.onclick=e=>{
  const b=e.target.closest('[data-gap]');if(!b||suppress||preview)return;
  const a=areas[+b.dataset.gap];if(a)suggestAt(a.x,a.y,e.detail===0)
 };
 tray.onclick=e=>{
  if(e.target.closest('.gap-hide')){dismiss()?.focus({preventScroll:true});return}
  const a=focus;if(!onBoard(a))return;
  if(e.target.closest('.gap-browse')){
   openLibrary('add');return
  }
  if(e.target.closest('[data-gap-split]')&&bundle.length){
   const list=[...tiles(),...bundle],first=tiles().length;
   if(valid(list))commit(list,first);
   if(!e.detail)$('layer').querySelector('.active')?.focus({preventScroll:true});
   return
  }
  const b=e.target.closest('[data-suggest]');if(!b)return;
  const t={...a,kind:b.dataset.suggest},list=[...tiles(),t];
  if(!valid(list)){showGaps();return}
  commit(list,list.length-1);
  if(!e.detail)$('layer').querySelector('.active')?.focus({preventScroll:true})
 };
 document.addEventListener('keydown',e=>{
  if(e.key!=='Escape'||tray.hidden||document.querySelector('dialog[open]'))return;
  dismiss()?.focus({preventScroll:true})
 });
 return {showGaps,gapDestination,suggestAt}
})();

const dd=$('displayDialog'),rd=$('roomDialog');
$('ddHours').insertAdjacentHTML('afterend',
 '<div id="ddSleep"><label class="dd-line" for="ddSleepEnabled"><strong>Overnight sleep</strong>'+
 '<input id="ddSleepEnabled" type="checkbox" role="switch" aria-controls="ddSleepHours" aria-describedby="ddSleepHelp"></label>'+
 '<p id="ddSleepHelp">Clear the screen to white and pause rotation, even in dark mode.</p>'+
 '<div id="ddSleepHours" hidden><div class="dd-pair">'+
 '<label>Sleep at<input type="time" step="60" id="ddSleepStart"></label>'+
 '<label>Wake at<input type="time" step="60" id="ddSleepEnd"></label></div>'+
 '<small id="ddSleepError" role="alert" hidden>Choose different sleep and wake times.</small>'+
 '<small>Every day on Pi time, across all profiles. At wake, the screen refreshes fully and rotation resumes with your usual timing.</small></div>'+
 '<div id="ddSleepStatus" role="status"></div><small id="ddWakeGuide" hidden>To wake now, turn off sleep, choose Save for all, then Apply to Pi.</small></div>');
const piTime=()=>validHM(hub?.readings?.panelTime)?hub.readings.panelTime:'';
const piClockLabel=()=>onPi?['Pi time',piTime(),hub.readings.panelZone].filter(Boolean).join(' '):'Browser time '+localHM(new Date());
const panelAsleep=()=>{
 const f=hub?.readings?.frame;
 return !!f?.sleeping&&(!f.wakeAt||f.wakeAt>Date.now()/1000)
};
function screenState(){
 const f=hub?.readings?.frame;
 if(!onPi)return 'Offline preview';
 if(f?.fault)return 'Display error';
 if(f?.sleeping){
  if(!panelAsleep())return 'Waiting for wake refresh';
  const saved=hub.project?.displayAll;
  if(hub.enabled&&(saved?.sleepEnabled===false||hub.started>f.sleepAt&&piTime()&&!sleepDue(saved,piTime())))return 'Wake requested';
  return 'Screen sleeping'
 }
 return f?.sleeping===false||f?.rendered?'Screen awake':'Checking screen'
}
function sleepControls(){
 const enabled=ddSettings.sleepEnabled,invalid=enabled&&!sleepTimesOK(ddSettings);
 $('ddSleepHours').hidden=!enabled;
 for(const el of [$('ddSleepStart'),$('ddSleepEnd')]){
  el.disabled=!enabled;
  el.setAttribute('aria-invalid',String(invalid))
 }
 $('ddSleepError').hidden=!invalid;
 $('ddSleepStatus').textContent=screenState()+' · '+piClockLabel();
 $('ddWakeGuide').hidden=!onPi||!hub.readings.frame?.sleeping||screenState()!=='Screen sleeping';
 $('ddZone').textContent=onPi?piClockLabel():'Preview · '+Intl.DateTimeFormat().resolvedOptions().timeZone
}
$('profilesBtn').onclick=()=>{
 const menu=$('profileCards');menu.replaceChildren();
 for(const [i,k] of keys.entries()){
  const b=document.createElement('button');
  b.type='button';b.dataset.jump=k;b.setAttribute('aria-pressed',String(k===current));
  b.innerHTML='<img alt=""><span><small>'+String(i+1).padStart(2,'0')+'</small><strong>'+safe(pname(k))+'</strong>'+(state.order.includes(k)?'<i aria-label="In rotation">'+ico('repeat')+'</i>':'')+'</span>';
  b.querySelector('img').src=document.querySelector('[data-profile="'+k+'"] img').src;
  b.onclick=()=>{$('profileDialog').close();go(k)};
  const note=document.createElement('em');note.textContent=D.profiles[k].description;b.append(note);
  const stamp=document.createElement('em');stamp.className='dashStyleStamp';
  stamp.textContent=state.layouts[k].length+' tiles · '+styleName(sheet(k).base)+' style';b.append(stamp);
  menu.append(b)
 }
 chooseGenre('All');$('profileDialog').showModal();$('profileDialog').scrollTop=0;$('genreBar').firstElementChild.focus({preventScroll:true})
};
$('profilesClose').onclick=()=>$('profileDialog').close();
$('profileDialog').onclose=()=>$('profileCards').replaceChildren();
let ddSettings,ddData,ddTab,ddPreviewTime=null,ddVersion=0;
const SIZES={values:'Main readings',labels:'Headers',details:'Small text',icons:'Header icons',meters:'Progress bars',art:'Pictures & diagrams'};
const genres={
 All:null,
 'Home & air':'at-home indoor-climate grove house-check dashboard',
 'Games & art':'arcade village grove orbit daylight',
 'Code & lab':'code-desk pipeline home-lab',
 'Power & travel':'energy-window meter-watch departure house-check',
 'Workshop':'print-bench arcade dashboard orbit',
 'Time & weather':'daylight hour-by-hour daily-brief after-dark village'
};
function chooseGenre(key){
 const bar=$('genreBar'),cards=$$('#profileCards [data-jump]');
 for(const btn of bar.children)btn.setAttribute('aria-pressed',String(btn.dataset.genre===key));
 for(const card of cards){
  const id=card.dataset.jump,origin=state.copies?.[id]?.origin||id;
  card.hidden=!!genres[key]&&!genres[key].split(' ').includes(origin)
 }
}
for(const [key,ids] of Object.entries(genres)){
 const b=document.createElement('button');b.type='button';b.textContent=key;b.dataset.genre=key;
 b.onclick=()=>chooseGenre(key);$('genreBar').append(b)
}
const extraSliders={
 bedRH:['Bedroom humidity',0,100,1,'%'],rate:['Price per kWh',0,8,.01,' kr'],hourEstimate:['Hour forecast',0,16,.1,' kWh'],hourGoal:['Hourly target',1,20,1,' kWh'],
 tvPower:['TV equipment',0,500,.1,' W'],rackPower:['Rack power',0,500,.1,' W'],lightsOn:['Lights on',0,32,1,''],door:['Door open',0,1,1,''],luxUp:['Light upstairs',0,1000,1,' lx'],luxDown:['Light downstairs',0,1000,1,' lx'],
 motionUp:['Motion upstairs',0,1,1,''],motionDown:['Motion downstairs',0,1,1,''],wan:['Internet',1,300,1,' ms'],commits:['Commits today',0,32,1,''],prs:['Open PRs',0,45,1,''],reviews:['Reviews due',0,25,1,''],issues:['Issues',0,99,1,''],buildMin:['Build time',1,85,1,' min'],buildOK:['Build passed',0,1,1,''],shortUse:['Codex · 5h',0,100,1,'%'],weeklyUse:['Codex · week',0,100,1,'%']
};

const SAMPLES={living:['Living room',0,35,.1,'°C'],bedroom:['Bedroom',0,35,.1,'°C'],outside:['Outside',-25,40,.1,'°C'],workshop:['Workshop',0,40,.1,'°C'],charge:['Enyaq',0,100,1,'%'],print1:['Printer 1',0,100,1,'%'],print2:['Printer 2',0,100,1,'%'],power:['Grid import',0,10,.01,' kW']};
const sampleSections={
 'Rooms & sky':'living bedroom outside workshop bedRH indoorRH co2 humidity wind rain feels',
 'Workshop & EV':'charge print1 print2 charging target',
 'Power':'power daily solar peak rate hourEstimate hourGoal tvPower rackPower',
 'Home':'lightsOn door luxUp luxDown motionUp motionDown',
 'Code & lab':'wan commits prs reviews issues buildMin buildOK shortUse weeklyUse'
};
const samplesNav=$('sampleJump');
samplesNav.add(new Option('All sample readings',''));
for(const k in sampleSections)samplesNav.add(new Option(k,k));
samplesNav.onchange=()=>{
 const ids=sampleSections[samplesNav.value]?.split(' ');
 for(const input of $$('#ddReadings input'))input.parentElement.hidden=!!ids&&!ids.includes(input.dataset.pref)
};
function sliderText(input,n){
 const key=input.dataset.pref;
 return key==='door'?+n?'Open':'Closed':key==='buildOK'?+n?'Passed':'Failed':key==='motionUp'||key==='motionDown'?+n?'Motion':'Clear':n+input.dataset.unit
}

const getModeLabel=m=>({night:'Dark',paper:'Light',theme:'Theme'})[m];
const whichTheme=(key,pref,when)=>{
 const mode=paperMode(pref,when);
 return mode!=='theme'?getModeLabel(mode):({night:'Dark',paper:'Light',lead:'Split',alternate:'Mixed'})[sheet(key).base.mode]
};
function settingsBadge(){
 const now=new Date(),pref=state.displayAll;
 const name=whichTheme(current,pref,now),schedule=pref.mode==='schedule';
 displaySummary();
 $('face').classList.toggle('dark-paper',name==='Dark');
 $('makeRoom').hidden=preview;
 if(onPi)return;
 $('demoBtn').title='Try sample readings for home, Enyaq and printers';
 $('demoBtn').setAttribute('aria-label','Sample data and scenarios')
}
const sliderMarkup=(key,label,min,max,step,unit,group)=>'<label class="dd-slider"><span>'+safe(label)+'</span><output></output><input aria-label="'+safe(label)+'" data-pref="'+key+'" data-set="'+group+'" data-unit="'+unit+'" type="range" min="'+min+'" max="'+max+'" step="'+step+'"></label>';
$('ddSizes').innerHTML=Object.entries(SIZES).map(([k,v])=>sliderMarkup(k,v,k==='art'?55:65,k==='art'?100:130,5,'%','settings')).join('');
Object.assign(SAMPLES,{charging:['Enyaq charging',0,11,.1,' kW'],target:['Charge limit',50,100,5,'%'],co2:['Indoor CO₂',400,2000,1,' ppm'],indoorRH:['Room humidity',0,100,1,'%'],humidity:['Outdoor humidity',0,100,1,'%'],wind:['Wind',0,25,.1,' m/s'],rain:['Rain chance',0,100,1,'%'],feels:['Feels like',-35,45,.1,'°C'],daily:['Imported today',0,150,.1,' kWh'],solar:['Solar output',0,10,.05,' kW'],peak:['Peak today',0,25,.1,' kW']});
Object.assign(SAMPLES,extraSliders);
$('ddReadings').innerHTML=Object.entries(SAMPLES).map(([k,p])=>sliderMarkup(k,...p,'sample')).join('');
$('ddDemos').innerHTML=Object.entries(DEMOS).map(([k,[name]])=>'<button type="button" data-demo="'+k+'">'+safe(name)+'</button>').join('');
function updateDdInputs(){
 for(const el of $$('#ddContent [data-content]'))el.value=ddSettings.content[el.dataset.content];
 for(const a of $$('#ddValues input[data-pref]')){
  const n=(a.dataset.set==='settings'?ddSettings:ddData)[a.dataset.pref];
  a.value=n;a.previousElementSibling.textContent=sliderText(a,n)
 }
 for(const b of $$('#ddValues [data-demo]'))b.setAttribute('aria-pressed',String(Object.keys(SAMPLES).every(k=>DEMOS[b.dataset.demo][1][k]===ddData[k])));
 for(const b of $$('#ddValues [data-dmode]'))b.setAttribute('aria-pressed',String(b.dataset.dmode===ddSettings.mode));
 $('ddStart').value=ddSettings.start;$('ddEnd').value=ddSettings.end;$('ddDay').value=ddSettings.day;
 $('ddSleepEnabled').checked=ddSettings.sleepEnabled;
 $('ddSleepStart').value=ddSettings.sleepStart;$('ddSleepEnd').value=ddSettings.sleepEnd;
 $('ddHours').hidden=ddSettings.mode!=='schedule';
 $('ddRise').value=ddData.sunrise==null?'':fromMin(ddData.sunrise);
 $('ddSet').value=ddData.sunset==null?'':fromMin(ddData.sunset);
 $('ddStart').disabled=$('ddEnd').disabled=$('ddHours').hidden;
 $('ddLocal').checked=ddSettings.localTime;$('ddHints').checked=ddSettings.showHints;$('ddPlay').checked=ddSettings.autoPlay;
 ddScreen()
}
function pickDdTab(tab){
 ddTab=tab;
 $('ddPaper').hidden=tab!=='paper';$('ddScale').hidden=tab!=='scale';$('ddData').hidden=tab!=='sample';
 $('ddContent').hidden=tab!=='content';$('ddCheck').hidden=tab==='scale'||tab==='content';
 for(const b of $$('#ddTabs button'))b.setAttribute('aria-pressed',String(b.dataset.dtab===tab));
 $('ddValues').scrollTop=0;ddPreviewTime=null;updateDdInputs()
}
function openDisplay(tab='paper'){
 ddSettings=clone(state.displayAll);ddData=clone(state.readings);
 $('ddProfile').replaceChildren(...keys.map(k=>new Option(pname(k),k)));
 $('ddProfile').value=current;
 $('allNotice').textContent='All profiles';dd.showModal();pickDdTab(tab)
}
async function ddScreen(){
 const n=++ddVersion,k=$('ddProfile').value,at=new Date(),check=ddSettings.mode==='schedule';
 if(onPi&&piTime())at.setHours(...piTime().split(':').map(Number),0,0);
 if(ddPreviewTime!==null)at.setHours(Math.floor(ddPreviewTime/60),ddPreviewTime%60,0,0);
 sleepControls();
 $('ddSlider').value=at.getHours()*60+at.getMinutes();$('ddTime').textContent=localHM(at);
 $('ddNow').classList.toggle('on',ddPreviewTime===null);
 const skyOK=ddData.sunrise!=null&&ddData.sunset!=null&&ddData.sunrise<ddData.sunset;
 const sleepOK=!ddSettings.sleepEnabled||sleepTimesOK(ddSettings);
 const valid=sleepOK&&skyOK&&(!check||Boolean(ddSettings.start&&ddSettings.end&&ddSettings.start!==ddSettings.end));
 $('ddMsg').textContent=valid?'All profiles':!sleepOK?'Check sleep times.':skyOK?'Set two different times.':'Check daylight hours.';
 $('ddMsg').classList.toggle('warning',!valid);
 $('ddSave').disabled=!valid;
 $('ddPill').textContent=whichTheme(k,ddSettings,at)+' paper';
 const note=valid&&ddTab==='content'?contentHelp():!valid?'Choose different start and end times in Day & night.':ddTab==='sample'?(k==='grove'?'Warmer branches grow more leaves.':k==='orbit'?'Each satellite moves with its percentage.':'Try Grove or Orbit in the dashboard menu to see the illustration respond.'):ddTab==='scale'?'Global sizes multiply each theme’s scale. Data and tile positions stay in place.':check?'Dark from '+ddSettings.start+' to '+ddSettings.end+' every day. The time slider only changes this preview.':'This applies to every dashboard, including copies. The original themes stay editable.';
 $('ddCallout').textContent=!skyOK?'In Sample data, choose a sunrise before sunset.':ddTab==='sample'&&k==='daylight'?'Slide the preview time to watch the sun or moon travel across the lake.':note;
 if(!valid)return;
 if(ddTab==='paper'&&sleepDue(ddSettings,localHM(at))){
  $('ddPill').textContent='Sleep · White';
  $('ddCallout').textContent='Sleep preview. The screen stays white until '+ddSettings.sleepEnd+' on the Pi. Move the slider to preview an awake hour.';
  const c=$('ddScreen').getContext('2d');c.fillStyle='#fff';c.fillRect(0,0,c.canvas.width,c.canvas.height);
  return
 }
 let result;
 if(onPi){
  await new Promise(resolve=>setTimeout(resolve,170));if(n!==ddVersion)return;
  const project=deviceProject();project.displayAll=clone(ddSettings);
  try{result=await hubPreview(k,0,project,ddPreviewTime)}catch(e){$('ddMsg').textContent=e.message;return}
 }else result=await compose(state.layouts[k],sheet(k),{pref:{...ddSettings,localTime:ddPreviewTime===null?ddSettings.localTime:true},data:{...ddData},at});
 if(n===ddVersion)$('ddScreen').getContext('2d').drawImage(result,0,0)
}
$('ddSlider').oninput=e=>{ddPreviewTime=+e.target.value;ddScreen()};
$('ddNow').onclick=()=>{ddPreviewTime=null;ddScreen()};
$('ddProfile').onchange=ddScreen;

$('displayForm').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;const p=b.dataset;
 if(p.dtab)return pickDdTab(p.dtab);
 if(p.dmode)ddSettings.mode=p.dmode;
 else if(p.demo)ddData={...DEMOS[p.demo][1],sunrise:ddData.sunrise,sunset:ddData.sunset};
 else if(p.sizing){
  const n={small:80,normal:100,large:115}[p.sizing];
  for(const k of Object.keys(SIZES))ddSettings[k]=k==='art'?Math.min(n,100):n
 }else return;
 updateDdInputs()
};
$('ddValues').oninput=e=>{
 const el=e.target,k=el.dataset.pref;
 if(el.dataset.content){ddSettings.content[el.dataset.content]=el.value;ddScreen();return}
 if(['ddRise','ddSet'].includes(el.id)){
  ddData[el.id==='ddRise'?'sunrise':'sunset']=el.value?el.valueAsNumber/60000:null;
  ddScreen();return
 }
 if(k){
  (el.dataset.set==='settings'?ddSettings:ddData)[k]=+el.value;
  el.previousElementSibling.textContent=sliderText(el,el.value);
  if(el.dataset.set==='sample')for(const b of $$('#ddDemos button'))b.setAttribute('aria-pressed','false')
 }else{
  const key={ddStart:'start',ddEnd:'end',ddDay:'day',ddSleepEnabled:'sleepEnabled',ddSleepStart:'sleepStart',ddSleepEnd:'sleepEnd',ddLocal:'localTime',ddHints:'showHints',ddPlay:'autoPlay'}[el.id];
  if(key)ddSettings[key]=el.type==='checkbox'?el.checked:el.value;
  if(key==='sleepEnabled'&&!ddSettings.sleepEnabled&&!sleepTimesOK(ddSettings)){
   ddSettings.sleepStart=state.displayAll.sleepStart;ddSettings.sleepEnd=state.displayAll.sleepEnd;
   $('ddSleepStart').value=ddSettings.sleepStart;$('ddSleepEnd').value=ddSettings.sleepEnd
  }
 }
 ddScreen()
};
$('ddRestore').onclick=()=>{
 if(ddTab==='sample')ddData=clone(SAMPLE_DEFAULTS);
 else if(ddTab==='content')ddSettings.content=clone(CONTENT_DEFAULTS);
 else for(const k of Object.keys(DISPLAY_DEFAULTS))if((ddTab==='scale')===Object.hasOwn(SIZES,k))ddSettings[k]=DISPLAY_DEFAULTS[k];
 ddPreviewTime=null;updateDdInputs()
};
$('displayForm').onsubmit=e=>{
 e.preventDefault();if($('ddSave').disabled)return;
 if(!ddSettings.start||!ddSettings.end||ddSettings.start===ddSettings.end){
  ddSettings.start=state.displayAll.start;ddSettings.end=state.displayAll.end
 }
 state.displayAll={...ddSettings};state.readings={...ddData};dd.close();save();examplesCache.clear();
 overlay();railState();paint();refreshRail();if(isLib()){displayCards();refreshTarget()}
 toast(onPi?'Draft updated for all profiles. Choose Apply to Pi to save.':$('saved').textContent.includes('last until')?'Changes last until this page closes.':'Settings saved for all profiles.')
};
$('displayBtn').onclick=()=>openDisplay();$('demoBtn').onclick=()=>openDisplay('sample');
$('ddClose').onclick=$('ddCancel').onclick=()=>dd.close();

// Recalculate by wall clock on the next minute, including after a suspended tab wakes.
let wallTimer,wallStamp='';
function minuteChange(force=false){
 clearTimeout(wallTimer);
 const now=new Date(),stamp=now.toDateString()+localHM(now);
 if((force||stamp!==wallStamp)&&$('rail').childElementCount){
  settingsBadge();examplesCache.clear();paint();refreshRail();
  if(dd.open)ddScreen();
  if(ST.open)drawStudio()
 }
 wallStamp=stamp;
 if(!document.hidden)wallTimer=setTimeout(()=>minuteChange(),60010-Date.now()%60000)
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)clearTimeout(wallTimer);else minuteChange(true)});
window.addEventListener('pageshow',()=>minuteChange());

let edge='right',roomPlan,roomVer=0;
function planRoom(side,amount){
 const col=['left','right'].includes(side),N=col?24:8,key=col?'x':'y',span=col?'w':'h',min=col?3:2;
 const leading=side==='left'||side==='top',size=N-amount;
 const latest=Array(N+1).fill(size),mapped=[];
 for(let i=N-1;i>=0;i--){
  latest[i]=latest[i+1];
  for(const t of tiles())if(t[key]===i)latest[i]=Math.min(latest[i],latest[i+t[span]]-min)
 }
 if(latest[0]<0)return null;
 for(let i=0;i<=N;i++){
  let lower=mapped.at(-1)||0;
  for(const t of tiles())if(t[key]+t[span]===i)lower=Math.max(lower,mapped[t[key]]+min);
  if(lower>latest[i])return null;
  mapped[i]=clamp(Math.round(i*size/N),lower,latest[i])
 }
 const list=tiles().map(t=>({...t,[key]:mapped[t[key]]+(leading?amount:0),[span]:mapped[t[key]+t[span]]-mapped[t[key]]}));
 if(!valid(list))return null;
 const area={x:col&&!leading?size:0,y:!col&&!leading?size:0,w:col?amount:24,h:col?8:amount};
 return {list,area}
}
function roomChoices(){
 const col=edge==='right'||edge==='left';
 $('roomDim').textContent=col?'Free columns':'Free rows';
 const opts=col?[3,4,5,6,7,8,9,10,11,12]:[2,3,4];
 $('roomSize').replaceChildren(...opts.filter(n=>planRoom(edge,n)).map(n=>new Option(col?n+' × 8 cells':'24 × '+n+' cells',n)));
 if(col&&planRoom(edge,5))$('roomSize').value='5';
 for(const b of $$('#roomChoices button'))b.setAttribute('aria-pressed',String(b.dataset.edge===edge));
 roomRender()
}
async function roomRender(){
 const version=++roomVer,amount=Number($('roomSize').value);
 roomPlan=amount?planRoom(edge,amount):null;
 $('roomSize').disabled=$('roomOK').disabled=!roomPlan;$('roomSpot').hidden=!roomPlan;
 if(roomPlan){
  const a=roomPlan.area;Object.assign($('roomSpot').style,pos(a));$('roomSpot').textContent='+ '+a.w+' × '+a.h;
  const smaller=roomPlan.list.filter((t,i)=>detailsFor(t)&&!detailsFor(tiles()[i]));
  $('roomAdvice').textContent=smaller.length?'Compact view for '+smaller.map(t=>name(t)).join(', ')+'. Your sources stay the same.':'All tiles stay in place relative to each other. Undo restores the original sizes.'
 }else $('roomAdvice').textContent='The tiles are already at their minimum size in this direction. Choose another edge.';
 let out;
 if(onPi){
  const project=deviceProject();if(roomPlan)project.layouts[current]=roomPlan.list;
  try{out=await hubPreview(current,0,project)}catch(e){$('roomAdvice').textContent=e.message;return}
 }else out=await compose(roomPlan?roomPlan.list:tiles());
 if(version===roomVer)$('roomScreen').getContext('2d').drawImage(out,0,0)
}
function openRoom(){
 edge=planRoom('right',3)?'right':'bottom';
 $('roomHint').textContent='Free a strip on '+pname(current)+' and choose what goes there.';
 roomChoices();rd.showModal()
}
$('makeRoom').onclick=openRoom;
$('roomSize').onchange=roomRender;
$('roomChoices').onclick=e=>{const b=e.target.closest('[data-edge]');if(!b)return;edge=b.dataset.edge;roomChoices()};
$('roomClose').onclick=$('roomCancel').onclick=()=>rd.close();
$('roomForm').onsubmit=e=>{
 e.preventDefault();if(!roomPlan)return;
 const {list,area}=roomPlan;rd.close();commit(list);
 if(state.displayAll.showHints)suggestAt(area.x+area.w/2,area.y+area.h/2);
 else toast('Space created. Use Add tile or drag a widget into it.')
};

const md=$('metricsDialog');
let mdCfg,mdOriginal,mdStart,mdSource,mdToken=0,mdBank,mdDrag,mdTime;
const mItems=()=>mdCfg.items;
const mKeys=()=>mItems().map(a=>a.key);
const mAuto=()=>mdOriginal||!mItems().length;
const mGroupName=k=>READ_GROUPS[k]?.[0]||'Other';
function updateMetricsButton(){
 const t=sel(),ok=true;
 $('metricsBtn').hidden=!ok;
 if(!ok)return;
 const custom=validReadout(t.readout);
 $('metricsBtn').innerHTML=ico('list')+'Readings'+(custom?' <b>'+t.readout.items.length+'</b>':'');
 $('metricsBtn').title='Choose readings and adjust value sizes';
 if(custom){
  $('desc').textContent=pretty(t.readout.format==='focus'?'spotlight':t.readout.format)+' · '+t.w+' × '+t.h+' cells';
  $('detailAdvice').hidden=true
 }
}
function setMdTab(tab){
 md.dataset.mode=tab;
 for(const b of $$('#mTabs button'))b.setAttribute('aria-pressed',String(b.dataset.mtab===tab))
}
function mOpen(){
 const t=sel();
 mdSource=artKinds.includes(t.kind)?suggestedSource(t):readGroup(t);
 mdOriginal=!validReadout(t.readout);mdStart=clone(t);
 mdCfg=mdOriginal?readPack([]):clone(t.readout);
 mdTime=state.displayAll.localTime?new Date():new Date(2026,11,16,18,5);
 mdBank=readValues(state.readings,mdTime);if(onPi)mdSource='live';
 $('mSearch').value='';$('mGroup').replaceChildren(...Object.keys(READ_GROUPS).map(k=>new Option(mGroupName(k),k)));
 $('mGroup').value=mdSource;
 $('mSource').textContent=name(t);$('mDim').textContent=t.w+' × '+t.h+' cells';
 setMdTab('choose');md.showModal();mDraw();$('mRight').scrollTop=0;$('mDesign').scrollTop=0
}
function mNewTile(){
 const t=clone(mdStart);delete t.readout;if(!mAuto())t.readout=clone(mdCfg);
 return t
}
async function mPreview(){
 const id=++mdToken,t=mNewTile(),style=partStyle(sheet(),index);
 style.mode=darkTile(style,index)?'night':'paper';
 let src;
 if(onPi){
  const project=deviceProject();project.layouts[current][index]=t;
  try{const out=await hubPreview(current,0,project);
  src=document.createElement('canvas');src.width=xpx(t.w);src.height=t.h*60;
  src.getContext('2d').drawImage(out,-xpx(t.x),-60*t.y)}catch{return}
 }else src=await compose([{...t,x:0,y:0}],{base:style,parts:{}},{at:mdTime});
 if(id!==mdToken||!md.open)return;
 const can=$('mPreview');can.width=xpx(t.w);can.height=60*t.h;
 can.getContext('2d').drawImage(src,0,0)
}
function mFill(n,pack=false){
 const keys=pack&&$('mGroup').value===mdSource?defaultKeys(mdStart):groupKeys($('mGroup').value);
 mdCfg.items=keys.slice(0,n).map(key=>({key,size:100}));mdOriginal=false;
 mDraw()
}
function mIcon(can){
 const m=mdBank[can.dataset.mark],c=can.getContext('2d');
 c.clearRect(0,0,72,72);unifiedMark(c,null,0,36,72,'black',{reading:m,d:state.readings,dt:mdTime})
}
$('seenList').textContent=HA_SEEN.size+' HA fields';
$('seenList').onclick=()=>{$('mGroup').value='ha';$('mGroup').onchange()};
function mAvailable(){
 $('seenList').setAttribute('aria-pressed',String($('mGroup').value==='ha'&&!$('mSearch').value));
 const txt=$('mSearch').value.trim().toLocaleLowerCase(),category=$('mGroup').value,selected=mKeys(),out=[];
 const keys=txt?Object.keys(mdBank):groupKeys(category);
 for(const key of keys){
  const m=mdBank[key];if(!m)continue;
  const source=Object.keys(READ_GROUPS).find(k=>groupKeys(k).includes(key));
  const longName=m.label+' '+mGroupName(source)+' '+sourceType(key)+' '+key+' '+(HA_SEEN.has(key)?'Home Assistant ':'')+(key==='co2'?'co2 carbon dioxide':'');
  if(txt&&!longName.toLocaleLowerCase().includes(txt))continue;
  const active=selected.includes(key);
  const origin=(category==='ha'||category==='play')&&['p1','p2','ev'].includes(source);
  const label=(txt||origin?mGroupName(source)+' · ':'')+m.label;
  out.push('<button type="button" data-field="'+key+'" aria-pressed="'+active+'" '+(!active&&selected.length>=8?' disabled':'')+'><canvas data-mark="'+key+'" width="72" height="72" aria-hidden="true"></canvas><span>'+safe(label)+'<b>'+safe(m.val)+'</b><small class="field-source" data-ha="'+HA_SEEN.has(key)+'">'+safe(sourceType(key))+'</small></span>'+ico(active?'check':'plus')+'</button>')
 }
 $('mCount').textContent=txt?out.length+' matches':keys.length+' in category';
 $('mLibrary').innerHTML=out.join('')||'<p>No matches. Try a room, device or reading.</p>';
 $$('#mLibrary [data-mark]').forEach(mIcon);
 $('mPacks').hidden=Boolean(txt);
 for(const b of $$('#mPacks button')){
  const n=Number(b.dataset.pack);
  b.hidden=n>keys.length;
  b.title='Replace the readings on this tile with the first '+n+' from '+mGroupName(category);
  b.setAttribute('aria-pressed',String(JSON.stringify(selected)===JSON.stringify(keys.slice(0,n))))
 }
}
function mDraw(){
 const n=mItems().length,empty=mAuto(),t=mdStart;
 $('mPreviewName').textContent=empty?'Original tile':n+' reading'+(n===1?'':'s')+' · '+({focus:'Spotlight',grid:'Grid',list:'List'})[mdCfg.format];
 $('mListTitle').textContent=empty?'Original layout':'On this tile · '+n+' / 8';
 $('mClear').hidden=empty;
 $('mList').innerHTML=empty?'<div class="m-empty"><span>Keep this tile’s footprint and choose what fits inside.</span><button class="bordered" data-mstart>Try four readings</button></div>':mItems().map(({key,size},i)=>{
  const m=mdBank[key],label=readLabel(m,mItems());
  return '<div class="m-row" data-row="'+i+'" draggable="true"><button class="icon" data-mup="'+i+'" '+(!i?'disabled':'')+' aria-label="Move '+safe(label)+' up">'+ico('up')+'</button><button class="icon" data-mdown="'+i+'" '+(i===n-1?'disabled':'')+' aria-label="Move '+safe(label)+' down">'+ico('down')+'</button><span title="'+safe(label)+'">'+safe(label)+'</span><b>'+safe(m.val)+'</b><select data-msize="'+i+'" aria-label="Value size for '+safe(label)+'">'+[50,65,80,90,100,115,130,150].map(p=>'<option '+(size===p?'selected':'')+' value="'+p+'">'+p+'%</option>').join('')+'</select><button class="icon" data-mremove="'+i+'" aria-label="Remove '+safe(label)+'">'+ico('close')+'</button></div>'
 }).join('');
 $('mScale').value=mdCfg.scale;$('mSize').textContent=mdCfg.scale+'%';
 $('mArt').value=mdCfg.art;$('mCaption').checked=mdCfg.captions;
 for(const b of $$('#mLayouts button'))b.setAttribute('aria-pressed',String(!empty&&b.dataset.mformat===mdCfg.format));
 $('mApply').disabled=!mdOriginal&&!n;
 const tiny=!empty&&t.w*t.h/n<4;
 $('mInfo').textContent=mdOriginal?'Choose a reading or try a preset.':!n?'Add at least one reading.':tiny?'Dense tile. Try fewer readings or a larger tile.':n===8?'Eight readings selected. Remove one to add another.':'Only this tile will change.';
 $('mExplain').textContent=empty?'Choose a layout to start with four related readings.':partStyle(sheet(),index).icons==='off'||t.icon==='none'?'This style hides icons. Enable them in Styles or choose the default tile icon.':'The first value leads in Spotlight. Each size multiplies the tile setting and fits the space available.';
 addFieldButtons();showMedia();mAvailable();mPreview()
}
function moveReading(i,j){
 if(j<0||j>=mItems().length||i===j)return;
 mdCfg.items.splice(j,0,mdCfg.items.splice(i,1)[0]);mDraw()
}
function mActivate(){if(mAuto()){mdOriginal=false;mdCfg.items=($('mGroup').value===mdSource?defaultKeys(mdStart):groupKeys($('mGroup').value)).slice(0,4).map(key=>({key,size:100}))}}
$('mGroup').onchange=()=>{$('mSearch').value='';mAvailable()};
$('mSearch').oninput=mAvailable;
$('mScale').oninput=e=>{mActivate();mdCfg.scale=+e.target.value;mDraw()};
$('mArt').onchange=e=>{mActivate();mdCfg.art=e.target.value;mDraw()};
$('mCaption').onchange=e=>{mActivate();mdCfg.captions=e.target.checked;mDraw()};
$('mList').onchange=e=>{if(e.target.matches('[data-msize]')){mItems()[+e.target.dataset.msize].size=+e.target.value;mPreview()}};
$('mList').ondragstart=e=>{
 const row=e.target.closest('[data-row]');if(!row)return;
 mdDrag=+row.dataset.row;e.dataTransfer.setData('text/plain',row.dataset.row);e.dataTransfer.effectAllowed='move'
};
$('mList').ondragover=e=>{if(mdDrag!==undefined){e.preventDefault();for(const el of $$('#mList [data-row]'))el.classList.toggle('over',el===e.target.closest('[data-row]'))}};
$('mList').ondrop=e=>{
 e.preventDefault();const r=e.target.closest('[data-row]');if(mdDrag!==undefined&&r)moveReading(mdDrag,+r.dataset.row);
 mdDrag=undefined;for(const el of $$('#mList .over'))el.classList.remove('over')
};
md.ondragend=()=>{mdDrag=undefined;for(const el of $$('#mList .over'))el.classList.remove('over')};
md.onclick=e=>{
 const b=e.target.closest('button');if(!b)return;const a=b.dataset;
 if(a.fieldEdit!==undefined)return openAssets(+a.fieldEdit);
 if(a.mtab)return setMdTab(a.mtab);
 if(a.mstart!==undefined)return mFill(4,true);
 if(a.pack)return mFill(+a.pack);
 if(a.mformat){mActivate();mdCfg.format=a.mformat;mDraw();return}
 if(a.field){
  const i=mKeys().indexOf(a.field);
  if(i>=0)mItems().splice(i,1);else if(mItems().length<8)mItems().push({key:a.field,size:100});
  mdOriginal=false;mDraw();
  const el=$('mLibrary').querySelector('[data-field="'+a.field+'"]');
  if(el)el.focus({preventScroll:true});
  return
 }
 if(a.mup!==undefined)return moveReading(+a.mup,+a.mup-1);
 if(a.mdown!==undefined)return moveReading(+a.mdown,+a.mdown+1);
 if(a.mremove!==undefined){mItems().splice(+a.mremove,1);mDraw();return}
 if(b.id==='mCancel'||b.id==='mClose')md.close();
 if(b.id==='mClear'){mdOriginal=false;mdCfg.items=[];mDraw()}
 if(b.id==='mOrig'){mdOriginal=true;mdCfg=readPack([]);mDraw()}
 if(b.id==='mApply'){
  const list=clone(tiles());list[index]=mNewTile();
  md.close();examplesCache.clear();commit(list);refreshRail()
 }
};
$('metricsBtn').onclick=mOpen;

// The asset chooser uses the same user folders, images, names and icons as the main library.
const assetDialog=$('assetDialog');
let assetIndex=-1,assetChoice='',assetList=[],assetFolders=[];
function effectiveAsset(){
 return mdCfg.picture===undefined&&mdStart.kind==='picture'?mdStart.asset:mdCfg.picture
}
function showMedia(){
 const art=sceneFor(effectiveAsset());
 $('mPhotoTitle').textContent=art?.name||'Choose picture';
 $('mPairControls').hidden=!art;
 $('mPosition').value=mdCfg.position||'before';
 $('mShare').value=mdCfg.share||35;
 $('mShareText').textContent=$('mShare').value+'%';
 $('mKeep').checked=!!mdStart.keepTile;
 const global=state.displayAll.content;
 const effective=viewTile(mNewTile(),state.displayAll);
 const inherited=!mdStart.keepTile&&Object.keys(global).some(k=>global[k]!==CONTENT_DEFAULTS[k]);
 $('mOverride').hidden=!inherited;
 if(effective.readout&&inherited){
  const r=effective.readout;
  $('mPreviewName').textContent=r.items.length+' reading'+(r.items.length===1?'':'s')+' · '+({focus:'Spotlight',grid:'Grid',list:'List'})[r.format];
  if(mAuto())$('mListTitle').textContent='Display default'
 }
 $('mFrom').textContent=mdStart.keepTile?'Using this tile’s saved layout and icon choices.':Object.keys(global).some(k=>global[k]!==CONTENT_DEFAULTS[k])?'Global settings → Content is active. Keep tile settings to ignore those overrides.':'Follows Global settings → Content across dashboards.'
}
function openAssets(index=-1){
 const photo=index<0;
 assetIndex=index;
 assetChoice=photo?effectiveAsset()||'':mdCfg.items[index].icon||'';
 assetList=photo?[...SCENES,...state.photos].map(a=>({key:a.id,label:a.name,src:a.src,group:a.group})):
  [{key:'',group:'',label:'Automatic'},{key:'none',group:'',label:'No icon'},
   ...dataGroups(ICON_GROUPS,(key,group)=>({key,label:prettyAsset(key),group}))];
 assetFolders=state.folders[photo?'picture':'icon'];
 const cats=[...new Set([...assetFolders.map(f=>f.name),...assetList.map(a=>a.group).filter(Boolean)])];
 $('assetCat').replaceChildren(new Option(photo?'All pictures':'All icons',''),...cats.map(k=>new Option(k,k)));
 $('assetTitle').textContent=photo?'Pair a picture':'Label & icon';
 $('assetLabelArea').hidden=photo;
 if(!photo){
  const a=mdCfg.items[index];
  $('assetLabel').value=a.label||'';
  $('assetLabel').placeholder=readLabel(mdBank[a.key],mItems());
  $('assetNames').replaceChildren(...[...Object.values(NAMES).flat(),...state.names].map(k=>new Option(k,k)))
 }
 $('assetSearch').value='';
 $('assetReset').textContent=photo?'No picture':'Use default';
 $('assetApply').textContent=photo?'Use picture':'Apply';
 assetDialog.dataset.pick=photo?'media':'marks';
 assetDialog.showModal();fillAssets();$('assetGrid').scrollTop=0
}
function fillAssets(){
 const q=caseSort($('assetSearch').value.trim()),cat=$('assetCat').value,folder=assetFolders.find(f=>f.name===cat),grid=$('assetGrid');
 grid.replaceChildren();
 for(const a of assetList){
  if(cat&&(folder?!folder.keys.includes(a.key):cat!==a.group)||q&&!caseSort(a.label+' '+a.group+' '+a.key).includes(q))continue;
  const b=document.createElement('button');b.type='button';b.dataset.pickKey=a.key;
  b.setAttribute('aria-pressed',String(assetChoice===a.key));
  if(a.src){const img=document.createElement('img');img.alt='';img.src=a.src;b.append(img)}
  else if(a.key==='none')b.innerHTML=ico('close');
  else familyIcon(b,a.key||null,mdBank[mItems()[assetIndex].key]);
  const label=document.createElement('span');label.textContent=a.label;b.append(label);
  grid.append(b)
 }
 if(!grid.childElementCount)grid.textContent='No matching assets.'
}
$('assetCat').onchange=()=>{$('assetSearch').value='';fillAssets()};
$('assetSearch').oninput=()=>{$('assetCat').value='';fillAssets()};
$('assetGrid').onclick=e=>{
 const b=e.target.closest('[data-pick-key]');if(!b)return;
 assetChoice=b.dataset.pickKey;
 for(const btn of $$('#assetGrid button'))btn.setAttribute('aria-pressed',String(btn===b))
};
$('assetCancel').onclick=$('assetClose').onclick=()=>assetDialog.close();
function finishAsset(reset=false){
 if(assetIndex<0){
  if(!reset&&!assetChoice)return;
  if(!mAuto()||!reset)mActivate();
  mdCfg.picture=reset?null:assetChoice;
  if(!reset)mdCfg.position='before';
 }else{
  const item=mItems()[assetIndex];
  item.label=reset?'':$('assetLabel').value.trim();
  item.icon=reset?'':assetChoice
 }
 assetDialog.close();mDraw()
}
$('assetApply').onclick=()=>finishAsset();$('assetReset').onclick=()=>finishAsset(true);
$('mKeep').onchange=e=>{mdStart.keepTile=e.target.checked;mDraw()};
$('mOverride').onclick=()=>{mdStart.keepTile=true;mDraw()};
$('mPicture').onclick=()=>openAssets();
$('mPosition').onchange=e=>{mActivate();mdCfg.position=e.target.value;mDraw()};
$('mShare').oninput=e=>{mActivate();mdCfg.share=+e.target.value;mDraw()};
function addFieldButtons(){
 for(const el of $$('#mList [data-row]')){
  const idx=+el.dataset.row,a=mItems()[idx],old=el.querySelector('span');
  const edit=document.createElement('button');
  edit.type='button';edit.className='field-edit';edit.dataset.fieldEdit=idx;
  edit.title='Edit label and icon · '+old.title;
  const cap=document.createElement('span');cap.textContent=a.label||old.textContent;
  if(a.icon!=='none')familyIcon(edit,a.icon||null,mdBank[a.key]);
  edit.append(cap);edit.insertAdjacentHTML('beforeend',ico('pencil'));old.replaceWith(edit)
 }
}

// A monochrome frame needs just one bit per pixel. PNG rows start with a
// filter byte. The high bit of each following byte is the leftmost pixel.
async function packScreen(canvas){
 const native=()=>{
  if(typeof canvas.toBlob==='function')return new Promise((resolve,reject)=>
   canvas.toBlob(file=>file?resolve(file):reject(new Error('Could not encode the screen.')),'image/png'));
  return canvas.convertToBlob({type:'image/png'})
 };
 const w=canvas.width,h=canvas.height;
 if(!w||!h)throw new RangeError('The screen has no pixels.');
 if(typeof CompressionStream!=='function')return native();
 try{
  const pixels=canvas.getContext('2d').getImageData(0,0,w,h).data;
  const stride=1+Math.ceil(w/8),rows=new Uint8Array(stride*h);
  for(let y=0,p=0;y<h;y++){
   const row=1+y*stride;
   for(let x=0;x<w;x++,p+=4){
    const v=pixels[p];
    // Never change shaded, coloured or transparent pixels to save space.
    if((v!==0&&v!==255)||pixels[p+1]!==v||pixels[p+2]!==v||pixels[p+3]!==255)return native();
    if(v)rows[row+(x>>3)]|=128>>(x&7)
   }
  }
  function chunk(type,payload=new Uint8Array(0)){
   const bytes=new Uint8Array(payload.length+12),view=new DataView(bytes.buffer);
   view.setUint32(0,payload.length);
   for(let i=0;i<4;i++)bytes[4+i]=type.charCodeAt(i);
   bytes.set(payload,8);
   let crc=0xffffffff;
   for(let i=4;i<bytes.length-4;i++){
    crc^=bytes[i];
    for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)
   }
   view.setUint32(bytes.length-4,~crc);
   return bytes
  }
  const header=new Uint8Array(13),view=new DataView(header.buffer);
  view.setUint32(0,w);view.setUint32(4,h);header[8]=1;
  const stream=new Blob([rows]).stream().pipeThrough(new CompressionStream('deflate'));
  const data=new Uint8Array(await new Response(stream).arrayBuffer());
  return new Blob([new Uint8Array([137,80,78,71,13,10,26,10]),chunk('IHDR',header),chunk('IDAT',data),chunk('IEND')],{type:'image/png'})
 }catch{
  return native()
 }
}

// The exported document gets pixels and timings only. A single snapshot
// works even when scripts are disabled in the embedding app.
async function makeScreenPage(frames){
 if(!Array.isArray(frames)||!frames.length)throw new Error('Choose at least one screen.');
 const pieces=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'">',
  '<style>html,body{margin:0;background:#000}img:not([hidden]){display:block;width:100vw;height:100vh;height:100dvh;object-fit:contain}</style>'];
 const ends=[];
 let cycle=0;
 for(const {blob,minutes} of frames){
  if(!blob||blob.type!=='image/png'||!blob.size)throw new Error('A screen image is missing.');
  if(frames.length>1){
   const ms=Math.round(Number(minutes)*60000);
   if(!Number.isSafeInteger(ms)||ms<1||!Number.isSafeInteger(cycle+ms))throw new RangeError('Choose positive screen durations.');
   ends.push(cycle+=ms)
  }
  const src=await new Promise((resolve,reject)=>{
   const reader=new FileReader();
   reader.onerror=()=>reject(reader.error);
   reader.onload=()=>resolve(reader.result);
   reader.readAsDataURL(blob)
  });
  pieces.push('<img alt=""'+(ends.length>1?' hidden':'')+' src="',src,'">')
 }
 if(frames.length>1)pieces.push('<script>(()=>{const frames=document.images,start=Date.now(),ends=',JSON.stringify(ends),
  ',cycle=ends[ends.length-1];let current=0,timer;',
  'function tick(){clearTimeout(timer);if(document.hidden)return;',
  'const time=Math.max(0,Date.now()-start)%cycle,next=ends.findIndex(end=>end>time);',
  'if(next!==current){frames[current].hidden=true;frames[next].hidden=false;current=next}',
  'timer=setTimeout(tick,Math.min(2147483647,ends[next]-time))}',
  'document.addEventListener("visibilitychange",tick);addEventListener("pageshow",tick);tick()})()<\/script>');
 return new Blob(pieces,{type:'text/html;charset=utf-8'})
}

// Exports are made from display pixels only. The file handle stays in this tab.
const screenBox=$('screenDialog');
let screenURL='',screenVersion=0,mirror=null,mirrorTimer=0;
const outExamples={
 html:['<iframe title="Paperboard" src="./screen.html" style="border:0;width:100%;aspect-ratio:17/6"></iframe>','The page contains frozen readings. With Saved rotation, it cycles through snapshots using the saved minutes.'],
 file:['<img src="./screen.png" alt="Paperboard" width="1360" height="480" style="max-width:100%;height:auto">','The app reads the latest file when this image loads. Reload it periodically to follow updates.'],
 api:['http://127.0.0.1:8765/screen.png','Start the optional screen feed on the same machine as the app. Use GET with If-None-Match to skip unchanged frames.'],
 view:['<iframe title="Paperboard" src="http://127.0.0.1:8765/screen.html" style="border:0;width:100%;aspect-ratio:17/6"></iframe>','Start the local feed with --embed-origin followed by your app’s exact origin. The viewer checks every 30 seconds. For HTTPS apps, proxy both files through the app’s origin.']
};
function outExample(){
 const [code,note]=outExamples[$('outExample').value];$('outCode').value=code;$('outNote').textContent=note
}
$('outExample').onchange=outExample;
$('outCopy').onclick=async()=>{
 try{await navigator.clipboard.writeText($('outCode').value);$('outCopy').textContent='Copied';setTimeout(()=>{$('outCopy').innerHTML=ico('copy')+'Copy code'},1600)}
 catch{$('outCode').focus();$('outCode').select()}
};
function saveBinary(blob,filename){
 const link=document.createElement('a'),url=URL.createObjectURL(blob);
 link.href=url;link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),30000)
}
function rotationFrame(start,at){
 const cycle=state.order.map(k=>({key:k,duration:60000*(state.durations?.[k]||state.minutes)}));
 const period=cycle.reduce((s,t)=>s+t.duration,0);
 let cursor=Math.max(0,at-start)%period;
 for(const step of cycle){if(cursor<step.duration)return {key:step.key,remaining:step.duration-cursor};cursor-=step.duration}
 return {key:state.order[0],remaining:60000}
}
function screenTarget(source,at){
 if(source==='~rotation')return rotationFrame(mirror?.start||+at,+at).key;
 return source==='~editor'?current:source
}
const outFrame=async(k,at=new Date())=>packScreen(onPi?await hubPreview(k):await compose(clone(state.layouts[k]),clone(sheet(k)),{at,data:clone(state.readings),pref:clone(state.displayAll)}));
function setOutStatus(text,bad=false){
 $('outStatus').textContent=text;$('outStatus').classList.toggle('error',bad)
}
function screenBadge(){
 $('screenBtn').classList.toggle('mirroring',!!mirror);
 $('screenBtn').title=mirror?'Updating '+mirror.file.name+' · Open to stop':'Export a screen or keep an image updated';
 $('outSource').disabled=!!mirror;
 $('outAction').textContent=mirror?'Stop updating the PNG':'Keep a PNG updated';
 $('outMirror').classList.toggle('mirroring',!!mirror);
 const supported=!!window.showSaveFilePicker;
 $('outMirror').disabled=!supported&&!mirror;
 $('outMirrorText').textContent=mirror?mirror.file.name+' · Last image stays on disk':supported?'Choose a file. Keep this tab open and awake for updates.':'File updates need a browser with local file access, such as desktop Chrome or Edge.'
}
function haltMirror(note,bad=false){
 clearTimeout(mirrorTimer);mirror=null;screenBadge();setOutStatus(note,bad);
 if(!screenBox.open&&bad)toast(note)
}
function queueMirror(delay=260){
 if(!mirror)return;
 if(mirror.busy){mirror.dirty=true;return}
 clearTimeout(mirrorTimer);mirrorTimer=setTimeout(writeScreen,delay)
}
async function writeScreen(){
 const job=mirror;if(!job||job.busy)return;
 job.busy=true;job.dirty=false;
 try{
  const dt=new Date(),key=screenTarget(job.source,dt);
  if(!keys.includes(key))return haltMirror('Dashboard removed. File updates stopped.',true);
  const blob=await outFrame(key,dt);if(mirror!==job)return;
  const bytes=new Uint8Array(await blob.arrayBuffer());
  if(mirror!==job)return;
  if(job.previous?.length===bytes.length&&bytes.every((v,i)=>v===job.previous[i])){
   if(screenBox.open)drawOutput();
   return
  }
  const stream=await job.file.createWritable();
  try{
   if(mirror!==job){await stream.abort();return}
   await stream.write(blob);
   if(mirror!==job){await stream.abort();return}
   await stream.close()
  }catch(e){try{await stream.abort()}catch{}throw e}
  if(mirror!==job)return;
  job.previous=bytes;
  job.last=localHM(dt)+' · '+pname(key)+' · '+Math.ceil(blob.size/1024)+' KB';
  setOutStatus('Updated '+job.last);
  if(screenBox.open)drawOutput();
 }catch{
  if(mirror===job)haltMirror('The file could not be updated. Select it again to resume.',true)
 }finally{
  job.busy=false;
  if(mirror===job){
   const now=Date.now();
   const next=job.source==='~rotation'?rotationFrame(job.start,now).remaining:60000;
   queueMirror(job.dirty?300:Math.min(next,60000-now%60000)+70)
  }
 }
}
$('outMirror').onclick=async()=>{
 if(mirror)return haltMirror('Updates stopped. The last image remains in your file.');
 const source=$('outSource').value;
 try{
  const file=await window.showSaveFilePicker({suggestedName:'screen.png',types:[{description:'PNG image',accept:{'image/png':['.png']}}],excludeAcceptAllOption:true});
  if(!file.name.toLowerCase().endsWith('.png'))return setOutStatus('Select a PNG file.',true);
  mirror={source,file,start:Date.now(),busy:false,dirty:false,last:''};
  screenBadge();setOutStatus('Writing the first frame…');queueMirror(0)
 }catch(e){setOutStatus(e.name==='AbortError'?'File selection cancelled.':'The browser could not grant file access. Try Save image instead.')}
};
async function drawOutput(){
 if(!screenBox.open)return;
 const ver=++screenVersion,source=$('outSource').value,dt=new Date(),k=screenTarget(source,dt),rotate=source==='~rotation';
 $('outName').textContent=pname(k);
 $('outCaption').textContent=rotate?$('summary').textContent+' · Uses saved minutes.':source==='~editor'?'Follows the editor, including dashboard changes.':'Only this dashboard. Switching tabs in the editor won’t change it.';
 $('outPageText').textContent=rotate?'Cycles through '+state.order.length+' snapshots at the saved cadence.':'One snapshot in a responsive, offline HTML page.';
 try{
  const blob=await outFrame(k,dt);
  if(ver!==screenVersion||!screenBox.open)return;
  if(screenURL)URL.revokeObjectURL(screenURL);
  screenURL=URL.createObjectURL(blob);$('outPreview').src=screenURL;
  $('outBytes').textContent=(blob.size/1024).toFixed(1)+' KB · PNG · Current frame only'
 }catch{setOutStatus('The screen could not be rendered.',true)}
}
function openOutput(){
 const source=mirror?.source||current;
 $('outSource').replaceChildren(new Option('Follow editor','~editor'),new Option('Profile · '+activeProfile().label,'~rotation'),...keys.map(k=>new Option(pname(k),k)));
 $('outSource').value=source;
 screenBadge();setOutStatus(mirror?.last?'Updated '+mirror.last:'');outExample();screenBox.showModal();drawOutput()
}
$('screenBtn').onclick=openOutput;
$('projectScreen').onclick=()=>{projectBox.close();openOutput()};
$('outSource').onchange=()=>{setOutStatus('');drawOutput()};
$('screenClose').onclick=()=>screenBox.close();
screenBox.onclose=()=>{screenVersion++;if(screenURL)URL.revokeObjectURL(screenURL);screenURL='';$('outPreview').removeAttribute('src')};
$('outPNG').onclick=async()=>{
 try{const dt=new Date();saveBinary(await outFrame(screenTarget($('outSource').value,dt),dt),'screen.png');$('outExample').value='file';outExample()}
 catch{setOutStatus('The PNG could not be created.',true)}
};
$('outHTML').onclick=async()=>{
 const btn=$('outHTML'),src=$('outSource').value,at=new Date(),ks=src==='~rotation'?state.order.slice():[screenTarget(src,at)];
 btn.disabled=true;setOutStatus('Building the screen page…');
 try{
  const frames=[];
  for(const k of ks)frames.push({blob:await outFrame(k,at),minutes:state.durations?.[k]||state.minutes});
  const file=await makeScreenPage(frames);saveBinary(file,'screen.html');
  $('outExample').value='html';outExample();
  setOutStatus('Saved '+frames.length+' snapshot'+(frames.length===1?'':'s')+' · '+(file.size/1024).toFixed(1)+' KB')
 }catch{setOutStatus('The screen page could not be created.',true)}
 finally{btn.disabled=false}
};
window.addEventListener('pageshow',()=>queueMirror(50));
document.addEventListener('visibilitychange',()=>{if(!document.hidden)queueMirror(50)});

// A downloaded project contains a clean copy of the app, data and an isolated draft.
const projectBox=$('projectBox');
function rememberProfile(){
 if(!playing){state.lastProfile=current;state.lastIndex=index}
}
function projectMenu(){ $('projectInfo').textContent='';projectBox.showModal() }
$('projectBtn').onclick=projectMenu;$('closeProject').onclick=()=>projectBox.close();
$('saveProject').onclick=async()=>{
 const id=crypto.getRandomValues(new Uint32Array(3)).join('-');
 syncSet();const initial=JSON.stringify({id,state:onPi?deviceProject():{...state,lastProfile:current,lastIndex:index}}).replace(/</g,'\\u003c');
 const pieces={CSS:paperCss,ATLAS:paperData,SOURCE:paperCode||await (await fetch('/editor.js')).text(),SEED:initial};
 const html=cleanPage.replace(/@@(CSS|ATLAS|SOURCE|SEED)@@/g,(_,k)=>pieces[k]);
 const url=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'})),a=document.createElement('a');
 a.href=url;a.download='Paperboard-'+activeProfile().label.replace(/[^a-z0-9_-]/gi,'-')+'-editable.html';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),30000);
 $('projectInfo').textContent='Open the downloaded HTML file in your browser to edit this copy.'
};

async function png(){
 const k=current;saveBinary(await outFrame(k),'Paperboard-'+k+'-sample.png')
}
function act(key){
 if(['swap','replace','size','label','add','icon','picture','example'].includes(key)){openPanel(key);return}
 switch(key){
 case 'undo':stop();withLibrary(()=>travel(history,future));break;
 case 'redo':stop();withLibrary(()=>travel(future,history));break;
 case 'prev':case 'next':go(keys[(keys.indexOf(current)+(key==='prev'?keys.length-1:1))%keys.length]);break;
 case 'back':case 'forward':$('rail').scrollBy({top:(key==='back'?-1:1)*$('rail').clientHeight*.88,behavior:'smooth'});break;
 case 'reset':stop();commit(clone(D.profiles[current].tiles),0,'reset');break;
 case 'delete':if(tiles().length>1)commit(tiles().filter((t,i)=>i!==index),index,'delete');break;
 case 'close':openPanel('');break;
 case 'preview':case 'edit':togglePreview(key);break;
 case 'export':png();break;
 case 'expand':if(document.fullscreenElement)document.exitFullscreen();else $('deck').requestFullscreen().catch(()=>toast('Use landscape mode for a larger display.'));break;
 case 'rotation':openRotation();break;
 case 'play':if(playing){stop();render()}else startPlay();break
 }
}
document.addEventListener('fullscreenchange',()=>$('popOut').hidden=!document.fullscreenElement);
if(!document.fullscreenEnabled)action('expand').hidden=true;
document.addEventListener('click',e=>{
 const btn=e.target.closest('button');if(!btn||btn.disabled)return;const d=btn.dataset;
 if(d.act)act(d.act);
 if(d.tile!==undefined&&!suppress)choose(+d.tile);
 if(d.profile)go(d.profile);

 if(d.to!==undefined)choose(+d.to);

});
document.addEventListener('keydown',e=>{
 if($('hubBox')?.open||document.querySelector('.pDialog[open]')||$('toolsFinder')?.open||screenBox.open||assetDialog.open||md.open||dd.open||rd.open||$('profileDialog').open||projectBox.open||ST.open||$('rotation').open||$('groupEditor').open||e.target.matches('input,select'))return;
 if(screenBox.open||assetDialog.open||md.open||dd.open||rd.open)return; if(e.key==='Escape'){if(libDrag){cancelLibDrag();return}if(panel)openPanel('');else if(preview)act('edit');return}
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='z'){e.preventDefault();act(e.shiftKey?'redo':'undo');return}
 const id=e.target.dataset.tile;if(id===undefined||preview)return;
 const dir={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(!dir)return;
 e.preventDefault();index=+id;const t=sel(),[dx,dy]=dir;
 commit(update(e.shiftKey?{w:t.w+dx,h:t.h+dy}:{x:t.x+dx,y:t.y+dy}));
 document.querySelector('[data-tile="'+index+'"]').focus({preventScroll:true})
});
const inside=(p,t)=>p.x>=t.x&&p.x<t.x+t.w&&p.y>=t.y&&p.y<t.y+t.h;
function gridpoint(e){
 const box=$('face').getBoundingClientRect();return {x:24*(e.clientX-box.left)/box.width,y:8*(e.clientY-box.top)/box.height}
}
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
$('layer').onpointerdown=e=>{
 if(e.button!==0||!e.isPrimary||drag)return;
 const button=e.target.closest('[data-tile]');if(!button)return;
 const i=+button.dataset.tile;drag={i,button,p:gridpoint(e),x:e.clientX,y:e.clientY,ptr:e.pointerId,resize:!!e.target.closest('.handle')};
 button.setPointerCapture(e.pointerId)
};
$('layer').onpointermove=e=>{
 const d=drag;if(!d||d.ptr!==e.pointerId)return;
 if(!d.start&&Math.hypot(e.clientX-d.x,e.clientY-d.y)<5)return;
 d.start=true;$('face').classList.add('moving');
 const p=gridpoint(e),dx=Math.round(p.x-d.p.x),dy=Math.round(p.y-d.p.y),t=tiles()[d.i];
 const other=tiles().findIndex(s=>inside(p,s));let result,label;
 if(d.resize){
  const w=clamp(t.w+dx,3,24-t.x),h=clamp(t.h+dy,2,8-t.y);
  result=update({w,h},d.i);
  if(!valid(result)){
   const hOnly=update({h},d.i),wOnly=update({w},d.i);
   if(w!==t.w&&valid(wOnly))result=wOnly;else if(h!==t.h&&valid(hOnly))result=hOnly
  }
  label=result[d.i].w+' × '+result[d.i].h;
 }else if(!inside(p,{x:0,y:0,w:24,h:8})){d.result=null;$('target').hidden=true;hint('Release outside the screen to cancel.');return}
 else if(other>=0&&other!==d.i){result=swap(d.i,other);label='Swap with '+name(tiles()[other])}
 else{
  const x=clamp(t.x+dx,0,24-t.w),y=clamp(t.y+dy,0,8-t.h);
  result=update({x,y},d.i);label='Column '+(x+1)+' · Row '+(y+1)
 }
 d.result=valid(result)?result:null;const ghost=$('target');ghost.hidden=false;
 Object.assign(ghost.style,pos(result[d.i]));ghost.classList.toggle('bad',!d.result);
 ghost.firstChild.textContent=innerWidth<620?(d.result?(d.resize?label:other>=0&&other!==d.i?'Swap':'Move'):'Full'):d.result?label:'Overlap';
 hint(d.result?label:'That area is occupied.')
};
function end(e){
 const d=drag;if(!d||d.ptr!==e.pointerId)return;drag=null;
 if(!d.start)return;$('face').classList.remove('moving');$('target').hidden=true;suppress=true;setTimeout(()=>suppress=false,0);
 if(e.type==='pointerup'&&d.result)withLibrary(()=>commit(d.result,d.i));else hint()
}
for(const ev of ['pointerup','pointercancel','lostpointercapture'])$('layer').addEventListener(ev,end);
$('rail').onscroll=()=>{
 const el=$('rail');action('back').disabled=el.scrollTop<=1;action('forward').disabled=el.scrollTop+el.clientHeight>=el.scrollHeight-2
};
window.addEventListener('resize',()=>{hint();updatePlayLabel();$('rail').onscroll()});
function installToolsFinder(){
 const trigger=$('findTools'),box=document.createElement('dialog');
 box.id='toolsFinder';box.setAttribute('aria-labelledby','finderHeading');
 box.innerHTML='<div class="finderHead"><strong id="finderHeading">Find in Paperboard</strong><button class="icon" aria-label="Close search">'+ico('close')+'</button></div>'+
  '<input id="finderQuery" type="text" autofocus autocomplete="off" spellcheck="false" role="combobox" aria-label="Search Paperboard" aria-autocomplete="list" aria-expanded="true" aria-controls="finderList" placeholder="Search tools, dashboards, readings…">'+
  '<small id="finderStatus" role="status"></small><div id="finderList" role="listbox" aria-label="Search results"></div>';
 document.body.append(box);
 const query=$('finderQuery'),list=$('finderList'),status=$('finderStatus');
 const fold=s=>s.toLocaleLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[-_]/g,' ');
 let catalog,results,active;
 function indexTools(){
  catalog=[];
  function add(type,title,run,extra=''){
   catalog.push({type,title,run,label:fold(title),text:fold([title,type,extra].join(' '))})
  }
  function tool(title,run,extra){add('Tool',title,run,extra)}
  tool('Profiles',openSetManager,'switch active rename duplicate');
  tool('New profile',()=>browseExamples(true),'create rotation');
  tool('Add dashboard',()=>browseExamples(false),'examples templates');
  for(const p of state.sets)add('Profile',p.label,()=>{if(p!==activeProfile()){syncSet();loadSet(p)}},'rotation');
  for(const k of originalKeys)add('Dashboard example',exampleName(k),()=>browseExamples(false,exampleName(k)),k);
  tool('Browse dashboards',()=>$('profilesBtn').click(),'profiles layouts gallery');
  tool('Edit tile',()=>openPanel(''),'selected inspector');
  tool('Choose readings',mOpen,'fields metrics sensors home assistant');
  tool('Rename tile',()=>browseDesk('label',''),'names labels title');
  tool('Size & position',()=>{if(panel!=='size')act('size')},'resize move width height');
  if(tiles().length>1)tool('Swap tiles',()=>{if(panel!=='swap')act('swap')},'reorder');
  tool('Add tile',()=>{browseDesk('replace','');$('placement').value='add';$('placement').onchange()},'split new');
  tool('Tile style',()=>openStyles(true),'customize font appearance');
  tool('Dashboard style',()=>openStyles(false),'apply theme styles colors dashboards');
  tool('Style guide',()=>{openStyles(false);setStTab('guide')},'typography inspiration');
  tool('Order & timing',()=>act('rotation'),'rotation schedule loop cadence minutes');
  tool('Global settings',()=>openDisplay(),'all dashboards display brightness size schedule night');
  tool('Connections',()=>hubOpen(),'Integration Hub data sources');if(!onPi)tool('Sample data',()=>openDisplay('sample'),'demo');
  tool('Project files',projectMenu,'save open copy backup');
  tool('Screen output',()=>$('screenBtn').click(),'export png');
  for(const [key,title] of Object.entries({replace:'Widgets',picture:'Pictures',icon:'Icons',example:'Tile ideas'}))
   tool(title,()=>browseDesk(key,''),'library');
  for(const key of keys)add('Dashboard',pname(key),()=>go(key),key);
  tiles().forEach((t,i)=>add('Tile · '+pname(current),name(t),()=>{openPanel('');choose(i)},D.widgets[t.kind].label));
  for(const t of [...THEMES,...state.favourites])add('Style',t.name,()=>{openStyles(false);stPick(t)},'theme '+t.id);
  for(const field of Object.values(readValues(state.readings,new Date()))){
   const group=Object.keys(READ_GROUPS).find(g=>groupKeys(g).includes(field.key));
   add('Reading · '+mGroupName(group),field.label,()=>{
    mOpen();$('mSearch').value=field.key;mAvailable()
   },field.key+(field.key==='co2'?' carbon dioxide':''))
  }
  function item(type,mode,title,key,group){
   add(type,title,()=>browseDesk(mode,title),[key,group].join(' '))
  }
  for(const k of widgetKeys)item('Widget','replace',D.widgets[k].label,k,D.widgets[k].group);
  for(const a of [...SCENES,...state.photos])item('Picture','picture',a.name,a.id,a.group);
  for(const [group,icons] of Object.entries(ICON_GROUPS))for(const k of icons)item('Icon','icon',prettyAsset(k),k,group);
  for(const a of [...featuredExamples(),...pairedExamples(),...EXAMPLES,...state.examples])
   item('Example','example',a.label||a.name,a.key||a.id,a.group);
  for(const g of Object.keys(READ_GROUPS))item('Example','example',mGroupName(g),'read-four-'+g,'Four readings')
 }
 function highlight(i){
  list.children[active]?.setAttribute('aria-selected','false');
  active=i;
  const row=list.children[i];
  if(!row){query.removeAttribute('aria-activedescendant');return}
  row.setAttribute('aria-selected','true');query.setAttribute('aria-activedescendant',row.id);
  row.scrollIntoView({block:'nearest'})
 }
 function filter(){
  const q=fold(query.value.trim()),terms=q.split(/\s+/);
  const rank=a=>a.label===q?0:a.label.startsWith(q)?1:a.label.includes(q)?2:3;
  results=q?catalog.filter(a=>terms.every(t=>a.text.includes(t))).sort((a,b)=>rank(a)-rank(b)):catalog.filter(a=>a.type==='Tool');
  status.textContent=!q?'Tools':results.length?results.length+' result'+(results.length===1?'':'s'):'No matches. Try a shorter search.';
  list.innerHTML=results.map((a,i)=>'<div role="option" aria-selected="false" id="finderOption'+i+'" data-result="'+i+'"><span>'+safe(a.title)+'</span><small>'+safe(a.type)+'</small></div>').join('');
  list.scrollTop=0;highlight(0)
 }
 function choose(i){
  if(!results[i])return;
  box.close();if(preview)act('edit');results[i].run()
 }
 function show(){
  if(!box.open){indexTools();query.value='';box.showModal();filter()}
  query.focus();query.select()
 }
 trigger.setAttribute('aria-haspopup','dialog');trigger.setAttribute('aria-keyshortcuts','Control+k Meta+k');
 trigger.onclick=show;box.querySelector('button').onclick=()=>box.close();
 query.oninput=filter;
 list.onclick=e=>{const row=e.target.closest('[data-result]');if(row)choose(+row.dataset.result)};
 box.onkeydown=e=>{
  e.stopPropagation();
  if(e.target!==query||e.isComposing||!results.length)return;
  if(e.key==='Enter'){e.preventDefault();choose(active)}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){
   e.preventDefault();highlight((active+(e.key==='ArrowDown'?1:-1)+results.length)%results.length)
  }
 };
 document.addEventListener('keydown',e=>{
  if(!(e.ctrlKey||e.metaKey)||e.altKey||e.key.toLowerCase()!=='k')return;
  e.preventDefault();
  if(box.open||!document.querySelector('dialog[open]'))show()
 },true)
}

// Keep the existing editor, tile selection, library and history on the same screen.
let lastSeenProfile='',lastTileId='',beforePreview=null;
// A dashboard stores the layout and base style. Tile overrides and shared display rules are independent.
let chosenBoards=[],previousScope='profile',stSampleKey='',styleInherit=false;
const styleName=s=>activePreset(s).name+(s.custom?' · edited':'');
const globalSummary=p=>(p.mode==='schedule'?'Dark '+p.start+'–'+p.end:p.mode==='theme'?'Follow each style':p.mode==='night'?'Always dark':'Always light')+(p.sleepEnabled?' · Sleep '+p.sleepStart+'–'+p.sleepEnd:'');
function reflectScope(){
 const base=styleName(sheet().base),b=$('stylesBtn'),own=sheet().parts[index];
 b.title='Change the style of '+pname(current);
 b.setAttribute('aria-label','Dashboard style · '+base+' · Change style for '+pname(current));
 $('themeWord').textContent=base;
 const inherited=own?styleName(own):'From dashboard';
 $('tileStyleState').textContent=inherited;
 $('partBtn').setAttribute('aria-label','Tile style for '+name(sel())+' · '+inherited);
 $('partBtn').title=own?'Only '+name(sel())+' uses this override':'Follows '+base+' on '+pname(current)
}
function displaySummary(){
 const btn=$('displayBtn'),msg=globalSummary(state.displayAll);
 btn.innerHTML=ico('sliders')+'<span class="scopeText"><strong>Global settings</strong><span>All profiles</span></span>';
 btn.title=msg+' · All profiles and dashboards';
 btn.setAttribute('aria-label','Global settings for all profiles · '+msg)
}
function installScopes(){
 const settings=$('displayBtn'),style=$('stylesBtn'),row=document.createElement('div');
 row.id='scopeRow';document.querySelector('#workSurface .tools').after(row);
 const small=matchMedia('(max-width:960px)');
 function place(){
  if(small.matches)row.append(style,settings);
  else{
   $('mobileRotation').before(settings);
   document.querySelector('#workSurface .switch').before(style)
  }
 }
 small.addEventListener('change',place);place();
 $('partBtn').innerHTML=ico('styles')+'<span class="scopeText"><strong>Tile style</strong><span id="tileStyleState"></span></span>';
 $('stScope').setAttribute('aria-label','Apply this style to');
 const target=ST.querySelector('.st-scope');
 target.querySelector('label').textContent='Style for';
 target.insertAdjacentHTML('beforeend','<button id="stChoose" type="button">Pick dashboards…</button>');
 const band=document.createElement('div');band.id='stBand';band.append(target);
 band.insertAdjacentHTML('beforeend','<div id="stGlobal"><button type="button" id="stAllSettings">'+ico('sliders')+'Global settings</button><span id="stGlobalInfo"></span></div>');
 ST.querySelector('.st-head').after(band);
 $('stAllSettings').onclick=()=>openDisplay();
 dd.addEventListener('close',()=>{if(ST.open){drawStudio();buildGallery()}});
 $('stChoose').onclick=chooseBoards;
 $('stPreviewName').insertAdjacentHTML('afterend','<label id="sampleBoard" hidden>Preview <select id="stSee" aria-label="Preview a selected dashboard"></select></label>');
 $('stSee').onchange=()=>{stSampleKey=$('stSee').value;drawStudio();buildGallery()};
 $('stScope').onchange=()=>{
  if(stScope()==='pick'){ $('stScope').value=previousScope;chooseBoards();return }
  previousScope=stScope();stSampleKey='';changeScope()
 };
 $('stStatus').insertAdjacentHTML('afterend','<button id="stFollow" class="bordered" hidden type="button">Use dashboard style</button>');
 $('stFollow').onclick=useBase;
 $('stNote').setAttribute('role','status');
 $('stNote').insertAdjacentHTML('beforebegin','<div id="styleReview"><b id="styleResult"></b></div>');
 $('styleReview').append($('stNote'));
 $('ddProfile').before(Object.assign(document.createElement('label'),{htmlFor:'ddProfile',textContent:'Preview only'}));
 $('ddProfile').setAttribute('aria-label','Preview only · choose a dashboard');
 $('displayTitle').textContent='Global settings';
 $('displayTitle').insertAdjacentHTML('afterend','<span id="allNotice">All dashboards</span>');
 $('ddSave').textContent='Save for all';
 $('ddTabs').insertAdjacentHTML('beforebegin','<p id="globalNote">These settings affect every dashboard. Each keeps its own style and tiles.</p>');
 $('stTabs').querySelector('[data-sttab="themes"]').textContent='Styles';
 $('stTabs').querySelector('[data-sttab="guide"]').textContent='Guide';
 $('styleTitle').lastChild.textContent='Appearance';
 $('stScope').addEventListener('keydown',e=>e.stopPropagation());
 document.body.insertAdjacentHTML('beforeend','<dialog id="boardChoice" aria-labelledby="choiceHead"><div><h2 id="choiceHead">Choose dashboards</h2><p>Apply the same style once. Future edits stay separate.</p><div id="checkTools"><button data-list="current">This one</button><button data-list="rotation">In rotation</button><button data-list="all">All</button><button data-list="none">Clear</button></div><div id="boardChecks"></div><footer><button id="cancelBoards" class="bordered">Cancel</button><button id="keepBoards" class="primary"></button></footer></div></dialog>');
 $('cancelBoards').onclick=()=>$('boardChoice').close();
 $('boardChecks').onchange=syncCount;
 $('checkTools').onclick=e=>{
  const set=e.target.closest('[data-list]')?.dataset.list;if(!set)return;
  const chosen={all:keys,current:[current],rotation:state.order,none:[]}[set];
  for(const el of $$('#boardChecks input'))el.checked=chosen.includes(el.value);
  syncCount()
 };
 $('keepBoards').onclick=()=>{
  chosenBoards=$$('#boardChecks input:checked').map(n=>n.value);if(!chosenBoards.length)return;
  $('boardChoice').close();stSampleKey='';scopeOptions('subset');changeScope()
 }
}
function syncCount(){
 const n=$$('#boardChecks input:checked').length;
 $('choiceHead').textContent='Dashboards in '+activeProfile().label;
 $('boardChoice').querySelector('p').textContent=n+' of '+keys.length+' selected. This applies the style once. Future edits stay separate.';
 $('keepBoards').disabled=!n;$('keepBoards').textContent=n?'Use '+n+' dashboard'+(n===1?'':'s'):'Choose at least one'
}
function chooseBoards(){
 const targets=stTargets();
 $('boardChecks').innerHTML=keys.map(k=>'<label><input type="checkbox" value="'+safe(k)+'" '+(targets.includes(k)?'checked':'')+'><span>'+safe(pname(k))+'</span><small>'+safe(styleName(sheet(k).base))+'</small></label>').join('');
 syncCount();$('boardChoice').showModal();$('boardChecks').scrollTop=0
}
function scopeOptions(scope){
 const choices={profile:'Dashboard · '+pname(current),part:'Tile · '+name(tiles()[stIndex]),rotation:'In rotation · '+state.order.length,all:'This profile · '+activeProfile().label+' ('+keys.length+')'};
 if(chosenBoards.length)choices.subset=chosenBoards.length===1?'Dashboard · '+pname(chosenBoards[0]):'Selection · '+chosenBoards.length+' dashboards';
 choices.pick='Choose dashboards…';
 $('stScope').replaceChildren(...Object.entries(choices).map(([k,n])=>new Option(n,k)));
 previousScope=scope;$('stScope').value=scope
}
function stTargets(){
 return ({rotation:state.order,all:keys,subset:chosenBoards})[stScope()]||[current]
}
function stSample(){
 const group=stTargets();
 return group.includes(stSampleKey)?stSampleKey:group.includes(current)?current:group[0]
}
function useBase(){
 styleInherit=true;stDraft=clone(sheet().base);stEdited=true;stBefore=false;
 if(stTab==='controls')buildControls();drawStudio();buildGallery()
}
function scopeFeedback(guide,part,item,k,mixed){
 const targets=stTargets(),many=targets.length>1,tile=tiles()[stIndex],saved=part?partStyle(sheet(),stIndex):sheet(k).base;
 const recipient=part?name(tile):many?targets.length+' dashboards':pname(targets[0]);
 const chosen=styleInherit&&part?'Dashboard style':styleName(stDraft);
 $('stBand').hidden=guide;
 $('sampleBoard').hidden=guide||!many;
 $('stPreviewName').hidden=many&&!guide;
 if(many&&!guide){
  if($('stSee').dataset.targets!==targets.join(',')){
   $('stSee').replaceChildren(...targets.map(id=>new Option(pname(id),id)));
   $('stSee').dataset.targets=targets.join(',')
  }
  $('stSee').value=k
 }
 $('stChoose').hidden=part;
 $('stChoose').textContent=stScope()==='subset'?'Edit list':innerWidth<=870?'Pick several':'Pick dashboards…';
 $('stChoose').classList.toggle('editing',stScope()==='subset');
 $('stGlobalInfo').textContent=globalSummary(state.displayAll);
 $('stApply').textContent=guide?'Try this style':'Apply to '+recipient;
 $('stApply').title=guide?'Preview on your own dashboard':chosen+' → '+(part?recipient:targets.map(pname).join(', '));
 $('styleResult').textContent=guide?'Example · '+exampleName(k):many?chosen+' · '+targets.map(pname).join(', '):styleName(saved)===chosen?'Current style · '+chosen:styleName(saved)+' → '+chosen;
 $('styleResult').title=$('styleResult').textContent;
 $('stNote').textContent=guide?'Try it with your own readings.':part?'Other tiles stay as they are.':many?'Applies once. Each dashboard keeps its layout and tile overrides.':mixed?'Individually styled tiles keep their own style.':'Only the look changes. Your readings and layout stay in place.';
 $('stPreviewName').textContent=guide?exampleName(k)+' · Example':pname(k)+'  /  '+(stBefore?'Saved':chosen);
 $('stStatus').textContent=guide?'Example dashboard with sample data':stBefore?'Saved appearance':part?name(tile)+(styleInherit||!sheet().parts[stIndex]&&!stEdited?' follows the dashboard style.':' · Only this tile will change.'):many?'Apply '+chosen+' once to '+targets.length+' dashboards. Future edits stay separate.':mixed?'Tiles with their own style stay unchanged.':'Styles change fonts, dividers and icons. The tiles stay in place.';
 $('stFollow').hidden=guide||!part||!sheet().parts[stIndex]||styleInherit||stTab==='controls';
}

function deskMount(){
 const tools=document.querySelector('#bench>.tools'),header=$('appHeader').firstElementChild,row=header.lastElementChild;
 $('bench').insertAdjacentHTML('afterbegin','<aside id="profileSide" aria-label="Dashboards"><div id="profileTop"><div><h2>Dashboards</h2><small id="profileNumber"></small><button id="showAll" class="icon" aria-label="Browse all dashboards" title="Browse all dashboards">'+ico('navGrid')+'</button></div><select id="filterProfiles" aria-label="Filter dashboards"></select></div><div id="sideBottom"></div></aside><section id="workSurface" aria-label="Dashboard editor"></section>');
 const side=$('profileSide'),bottom=$('sideBottom');
 side.insertBefore($('film'),bottom);
 for(const group of [...Object.keys(genres),'In rotation','My copies'])$('filterProfiles').add(new Option(group==='All'?'All dashboards':group,group));
 $('filterProfiles').onchange=()=>{$('rail').scrollTop=0;deskRail(true)};
 $('showAll').onclick=()=>$('profilesBtn').click();
 $('addGroup').append($('makeRoom'));
 $('makeRoom').innerHTML=ico('replace')+'Make room';
 const summary=$('summary');
 bottom.append(summary);
 const rot=action('rotation').id==='summary'?document.querySelector('header [data-act="rotation"]'):action('rotation');
 bottom.prepend(rot);
 const surface=$('workSurface');
 surface.append(tools,$('deck'),$('hintbar'),document.querySelector('#bench>footer'));
 $('deck').insertBefore($('hintbar'),$('selected'));
 const identity=header.querySelector('.identity');
 identity.replaceChildren(identity.querySelector('.brand'),$('projectBtn'));
 const finder=document.createElement('button');finder.id='findTools';finder.setAttribute('aria-label','Search tools, dashboards and assets');
 finder.innerHTML=ico('navFind')+'<span>Find anything</span><kbd>Ctrl K</kbd>';
 header.insertBefore(finder,row);
 const share=document.createElement('button');share.id='exportMenuBtn';share.className='primary';share.innerHTML=ico('download')+'<span>Export</span>'+ico('down');share.setAttribute('popovertarget','exportMenu');share.setAttribute('aria-label','Export and screen output');
 const menu=document.createElement('div');menu.id='exportMenu';menu.popover='auto';menu.setAttribute('aria-label','Export options');
 menu.append($('exportBtn'),$('screenBtn'));menu.insertAdjacentHTML('beforeend','<button id="downloadProject">'+ico('copy')+'Save editable project</button>');
 document.body.append(menu);
 $('screenBtn').innerHTML=ico('monitor')+'Screen &amp; mirror';
 $('exportBtn').innerHTML=ico('download')+'Save PNG';
 menu.addEventListener('click',e=>{if(e.target.closest('button'))menu.hidePopover()});
 $('downloadProject').onclick=()=>$('saveProject').click();
 const mobile=document.createElement('button');mobile.id='mobileRotation';mobile.setAttribute('aria-label','Edit rotation');mobile.title='Rotation';mobile.innerHTML=ico('repeat')+'<span>Rotation</span>';mobile.onclick=()=>act('rotation');
 row.replaceChildren($('demoBtn'),$('displayBtn'),mobile,share);
 row.id='appActions';
 const navBtn=document.createElement('button');navBtn.id='menuBtn';navBtn.className='bordered';navBtn.innerHTML=ico('navDots')+'Menu';navBtn.setAttribute('aria-expanded','false');navBtn.setAttribute('aria-controls','appActions');header.append(navBtn);
 function toggleMenu(open){
  navBtn.setAttribute('aria-expanded',String(open));
  $('appHeader').classList.toggle('menuOpen',open)
 }
 navBtn.onclick=()=>toggleMenu(!row.matches('.menuOpen #appActions'));
 document.addEventListener('click',e=>{
  if(!navBtn.contains(e.target)&&navBtn.getAttribute('aria-expanded')==='true')toggleMenu(false)
 });
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&navBtn.getAttribute('aria-expanded')==='true'){toggleMenu(false);navBtn.focus()}});
 const fold=matchMedia('(max-width:695px)');
 function moveProject(){toggleMenu(false);if(fold.matches)row.prepend($('projectBtn'));else identity.append($('projectBtn'))}
 fold.addEventListener('change',moveProject);moveProject();
 const preview=action('preview'),exit=action('edit');exit.id='exitPreview';
 preview.className='previewLink';exit.className='previewLink';
 const first=tools.firstElementChild;
 $('profilesBtn').insertAdjacentHTML('afterbegin','<span class="localProfiles">'+ico('navGrid')+'Dashboards</span>');
 $('stylesBtn').innerHTML=ico('styles')+'<span class="scopeText"><strong>Dashboard style</strong><span id="themeWord"></span></span>'+ico('down');
 const top=tools.lastElementChild;
 top.insertBefore($('stylesBtn'),top.querySelector('.switch'));
 const prev=action('prev'),next=action('next');
 const headline=document.createElement('div');headline.id='headline';first.insertBefore(headline,first.firstChild);headline.append(first.querySelector('h1'),prev,next);
 const bar=$('previewBar');bar.lastElementChild.querySelector('[data-act=edit]').remove();
 const previewExit=document.createElement('button');previewExit.className='bordered';previewExit.innerHTML=ico('pencil')+'Edit layout';previewExit.onclick=()=>act('edit');bar.lastElementChild.append(previewExit);
 $('styleTitle').setAttribute('aria-live','polite');
 $('targetPicker').setAttribute('tabindex','-1');$('targetPicker').setAttribute('aria-hidden','true');
 $('tileSelect').onchange=()=>choose(+$('tileSelect').value);
 $('dockBack').onclick=$('editTileTab').onclick=()=>{openPanel('');$('editTileTab').focus({preventScroll:true})};
 $('stylesBtn').onclick=()=>openStyles(false);
 $('partBtn').onclick=()=>openStyles(true);
 installScopes();
 $('intent').onclick=e=>{
  const b=e.target.closest('[data-intent]');if(!b)return;
  $('placement').value=b.dataset.intent;$('placement').onchange();
  $('intent').querySelector('[aria-pressed=true]')?.focus({preventScroll:true})
 };
 $('intent').insertAdjacentElement('afterend',$('placement'));
 $('placement').hidden=true;
 $('selected').insertAdjacentElement('afterend',$('drawer'));
 $('selected').insertAdjacentElement('afterend',$('suggestions'));
 $('library').querySelector('[data-act=close]').hidden=true;
 $('libHelp').setAttribute('aria-live','polite');
 const filters=$('library').querySelector('.lib-tools');
 filters.before($('titleForm'));
 filters.insertAdjacentHTML('afterbegin','<div id="smallCategory"><select id="catPick" aria-label="Library category"></select></div>');
 $('catPick').onchange=()=>{const b=$$('#categories button').find(n=>n.dataset.group===$('catPick').value);if(b)b.click()};
 function fitFilters(){
  if(!isLib()||filters.clientWidth===0)return;
  const cats=$('categories');
  const wide=innerWidth>695;
  filters.classList.remove('compactCategories');
  if(wide&&(innerWidth<=960||cats.scrollWidth>cats.clientWidth+1))filters.classList.add('compactCategories')
 }
 const categories=new MutationObserver(()=>{
  $('catPick').replaceChildren(...$$('#categories button').map(b=>new Option(b.dataset.group==='All'?'All categories':b.dataset.group,b.dataset.group,false,b.getAttribute('aria-pressed')==='true')))
  fitFilters()
 });
 new ResizeObserver(fitFilters).observe(filters);
 categories.observe($('categories'),{childList:true,attributes:true,subtree:true,attributeFilter:['aria-pressed']});
 $('categories').addEventListener('wheel',e=>{const el=$('categories');if(el.scrollWidth>el.clientWidth&&Math.abs(e.deltaY)>Math.abs(e.deltaX)){const n=el.scrollLeft;el.scrollLeft+=e.deltaY;if(n!==el.scrollLeft)e.preventDefault()}},{passive:false});
 $('ctrl').addEventListener('keydown',e=>{
  if(!['ArrowRight','ArrowLeft'].includes(e.key))return;
  const a=$$('#ctrl button'),i=a.indexOf(e.target);
  if(i<0)return;e.preventDefault();a[(i+a.length+(e.key==='ArrowRight'?1:-1))%a.length].focus()
 });
 if(typeof installToolsFinder==='function')installToolsFinder()
}
function deskRail(refilter=false){
 const selFilter=$('filterProfiles'),filter=selFilter.value;
 const match=k=>filter==='All'||filter==='In rotation'&&state.order.includes(k)||filter==='My copies'&&!!state.copies[k]||genres[filter]?.split(' ').includes(state.copies[k]?.origin||k);
 if(current!==lastSeenProfile&&!refilter&&!match(current)){selFilter.value='All';return deskRail()}
 const changed=lastSeenProfile!==current;lastSeenProfile=current;let count=0;
 for(const el of $$('#rail [data-profile]')){
  const k=el.dataset.profile;
  el.hidden=!match(k);if(el.hidden)continue;
  count++;
  const small=el.querySelector('small');small.textContent=state.copies[k]?'Copy':String(keys.indexOf(k)+1).padStart(2,'0');
  let meta=el.querySelector('.dashboardMeta');
  if(!meta){meta=document.createElement('span');meta.className='dashboardMeta';el.append(meta)}
  const tileCount=state.layouts[k].length;
  meta.textContent=tileCount+' tile'+(tileCount===1?'':'s')+' · '+styleName(sheet(k).base)+' style';
  const on=state.order.includes(k),badge=el.querySelector('i');
  badge.innerHTML=on?ico('repeat')+' '+(state.durations?.[k]||state.minutes)+'m':'';
  badge.setAttribute('aria-label',on?'In rotation':'');
 }
 $('profileNumber').textContent=count;
 const rail=$('rail');let msg=$('railMessage');
 if(!msg){msg=document.createElement('p');msg.id='railMessage';rail.append(msg)}
 msg.hidden=!!count;msg.textContent='No dashboards in this group. Use Project to make a copy.';
 if(!refilter&&(changed||$('rail').scrollTop===0)){
  const active=rail.querySelector('.current');
  if(active&&!active.hidden){
   const r=rail.getBoundingClientRect(),a=active.getBoundingClientRect();
   if(a.top<r.top||a.bottom>r.bottom)rail.scrollTop+=a.top-r.top-10
  }
 }
}
function revealLibrary(){
 if(document.fullscreenElement)return;
 const bar=$('dockNav').getBoundingClientRect();
 if(bar.bottom>innerHeight-75&&innerHeight>445)window.scrollBy({top:bar.bottom-innerHeight+225,behavior:'instant'})
}
function browseDesk(p,query=''){
 if(preview)act('edit');
 if(panel!==p){if(isLib()&&$('placement').value==='add')$('placement').value='replace';openLibrary(p)}
 $('search').value=query;$('search').oninput();
 $('gallery').scrollTop=0;revealLibrary()
}
function togglePreview(key){
 stop();
 if(key==='preview'){
  beforePreview={panel,k:current,idx:index,scroll:$('gallery').scrollTop};
  preview=true;panel='';render()
 }else{
  const was=beforePreview;beforePreview=null;preview=false;
  const back=was&&was.k===current&&was.idx===index&&libKeys.includes(was.panel);
  if(back)panel=was.panel;
  withLibrary(()=>render());
  if(back&&isLib())$('gallery').scrollTop=was.scroll
 }
}
function refreshIntent(){
 if(!isLib())return;
 const mode=$('placement').value,add=mode==='add',t=sel();
 const options=Array.from($('placement').options);
 const label={replace:'Replace tile',apply:panel==='icon'?'Change icon':'Rename',pair:'With readings',add:'Add tile'};
 $('intent').innerHTML=options.map(o=>'<button type="button" data-intent="'+o.value+'" aria-pressed="'+(o.value===mode)+'">'+label[o.value]+'</button>').join('');
 const op=mode==='apply'?(panel==='icon'?'Only the icon changes':'Only the name changes'):mode==='pair'?(validReadout(t.readout)?'Keep current readings beside the picture':'Show the picture beside suggested readings'):add?(space('clock')?'Add in empty space':(t.w>=6||t.h>=4)?'Split the selected tile':'Choose a larger tile to split'):panel==='picture'?'Replace the contents with a picture':panel==='label'?'Replace the contents with text':panel==='icon'?'Replace the contents with an icon':'Replace the tile content';
 $('intentNote').textContent=op;
 action('add').classList.toggle('on',add);
 $('placement').title=op
}
function deskState(){
 const mode=preview?'preview':isLib()?'library':panel?'arrange':'edit';
 $('bench').dataset.mode=mode;$('deck').dataset.panel=panel||'edit';
 $('selected').dataset.panel=panel||'edit';
 $('editActions').hidden=mode!=='edit';
 $('applyActions').hidden=!isLib();

 $('dockBack').hidden=mode==='edit';
 $('tileCrop').hidden=mode!=='edit';
 $('addGroup').hidden=preview;
 $('editTileTab').setAttribute('aria-pressed',String(panel==='label'||!isLib()));

 for(const el of $$('#ctrl [data-act]'))el.setAttribute('aria-pressed',String(el.dataset.act===panel));

 const namePane=panel==='label';
 $('editTileTab').classList.toggle('renaming',namePane);
 $('targetLabel').textContent=namePane?'Rename tile':panel==='swap'?'Swap tile':panel==='size'?'Resize tile':'Selected tile';
 if(isLib())refreshIntent();
 const id=JSON.stringify([current,tiles().map(t=>[name(t),t.w,t.h])]);
 if(id!==lastTileId){
  $('tileSelect').replaceChildren(...tiles().map((t,i)=>new Option((i+1)+'. '+name(t)+' · '+t.w+' × '+t.h,i)));
  lastTileId=id
 }
 $('tileSelect').value=String(index);$('tileSelect').title='Selected tile · '+name(sel())+' · Choose another';
 reflectScope()
}
// A profile owns its dashboards. Templates come only from the immutable bundled atlas.
const exampleName=k=>D.profiles[k].label;
const activeProfile=()=>state.sets.find(s=>s.id===state.activeSet);
const freshID=kind=>kind+'-'+crypto.getRandomValues(new Uint32Array(2)).join('-');
const minuteOK=n=>Number.isInteger(n)&&n>=1&&n<=1440;
const originOf=k=>state.copies[k]?.origin||k;
const boardName=k=>state.boardLabels?.[k]||exampleName(k);
const lengthOf=(p,k)=>p.durations?.[k]||p.minutes;
const cycleMinutes=p=>p.order.reduce((n,k)=>n+lengthOf(p,k),0);
const profileLength=p=>p.order.length===1?'Fixed':cycleMinutes(p)+' min loop';
const profileSummary=p=>p.order.length+' dashboard'+(p.order.length===1?'':'s')+' · '+profileLength(p);
const setDefaultIndex=k=>Math.min(state.layouts[k].length-1,originOf(k)==='at-home'?4:0);
function syncSet(){
 const p=activeProfile();
 if(!p)return;
 const members=new Set(keys);
 state.order=[...new Set(state.order.filter(k=>members.has(k)))];
 if(!state.order.length)state.order=[keys[0]];
 const order=new Set(state.order);
 keys.splice(0,keys.length,...state.order,...keys.filter(k=>!order.has(k)));
 p.boards=keys.slice();p.order=state.order.slice();p.durations=clone(state.durations||{});p.minutes=state.minutes;
 p.lastKey=keys.includes(state.lastProfile)?state.lastProfile:p.order[0];
 p.lastIndex=state.lastIndex??0;
}
function readSet(p){
 state.activeSet=p.id;keys.splice(0,keys.length,...p.boards);
 state.order=p.order.slice();state.minutes=p.minutes;state.durations=clone(p.durations);
 current=keys.includes(p.lastKey)?p.lastKey:p.order[0];
 index=Number.isInteger(p.lastIndex)&&p.lastIndex>=0?Math.min(tiles().length-1,p.lastIndex):setDefaultIndex(current);
 state.lastProfile=current;state.lastIndex=index
}
function hydrateProfiles(){
 state.boardLabels=state.boardLabels||{};
 const all=keys.slice(),known=new Set(all),owned=new Set();
 const sets=[];
 for(const p of Array.isArray(state.sets)?state.sets:[]){
  if(!p||!/^set-\d+-\d+$/.test(p.id)||!Array.isArray(p.boards)||sets.some(q=>q.id===p.id))continue;
  const boards=[...new Set(p.boards.filter(k=>known.has(k)&&!owned.has(k)))];if(!boards.length)continue;
  const order=[...new Set((Array.isArray(p.order)?p.order:[]).filter(k=>boards.includes(k)))];
  if(!order.length)order.push(boards[0]);
  const durations=Object.fromEntries(Object.entries(p.durations||{}).filter(([k,n])=>boards.includes(k)&&minuteOK(n)));
  sets.push({...p,label:String(p.label||'Home'),boards,order,durations,minutes:minuteOK(p.minutes)?p.minutes:5});
  boards.forEach(k=>owned.add(k))
 }
 if(!sets.length){
  const order=[...new Set(state.order.filter(k=>known.has(k)))];
  if(!order.length)order.push(originalKeys[0]);
  // Migrate earlier edits, custom copies, timing overrides and the last opened dashboard.
  const used=all.filter(k=>state.copies[k]||k===state.lastProfile||state.durations?.[k]||state.appearances[k]||
   JSON.stringify(state.layouts[k])!==JSON.stringify(D.profiles[k].tiles));
  sets.push({id:freshID('set'),label:'Home',boards:[...new Set([...order,...used])],order,minutes:state.minutes,
   durations:clone(state.durations||{}),lastKey:state.lastProfile||order[0],lastIndex:state.lastIndex})
 }
 state.sets=sets;
 readSet(activeProfile()||sets[0]);syncSet()
}
function leaveSet(){
 stop();preview=false;panel='';beforePreview=null;
 history=[];future=[];examplesCache.clear();lastSeenProfile='';lastTileId='';
 if(mirror&&!['~editor','~rotation'].includes(mirror.source))haltMirror('Fixed dashboard mirror stopped when switching profiles.');
}
function loadSet(p){
 leaveSet();readSet(p);save();rail();render();$('rail').scrollTop=0;
 toast('Active profile · '+p.label)
}
function uniqueLabel(label,list){
 const names=new Set(list.map(caseSort));
 const stem=label.slice(0,40);
 if(!names.has(caseSort(stem)))return stem;
 let n=2,next;do{next=stem.slice(0,35)+' '+n++}while(names.has(caseSort(next)));
 return next
}
function makeSavedBoard(from,existing=[],copy=false,label=''){
 const origin=originOf(from),id=freshID('copy');
 const title=uniqueLabel(label||(copy?pname(from):exampleName(origin)),existing.map(pname));
 state.copies[id]={origin,label:title};
 state.layouts[id]=clone(copy?state.layouts[from]:D.profiles[origin].tiles);
 state.appearances[id]=copy?clone(sheet(from)):{base:clone(getTheme(origin).style),parts:{}};
 D.profiles[id]={...D.profiles[origin],label:title};D.thumbs[id]=D.thumbs[origin];
 return id
}
function addSavedBoard(source,copy=false,label=''){
 const id=makeSavedBoard(source,keys,copy,label);
 stop();preview=false;panel='';beforePreview=null;
 for(const snapshot of [...history,...future])snapshot.styles[id]=clone(state.appearances[id]);
 keys.push(id);state.order.push(id);syncSet();rail();go(id);
 toast(pname(id)+' added to '+activeProfile().label+' · '+state.minutes+' min')
}
function newSet(title,minutes,templates,copy=false){
 syncSet();
 const old=activeProfile(),members=[],durations={},map=new Map();
 for(const key of templates){
  const id=makeSavedBoard(key,members,copy);
  members.push(id);map.set(key,id);
  if(copy&&old.durations[key])durations[id]=old.durations[key]
 }
 const order=copy?old.order.map(k=>map.get(k)):members.slice();
 const p={id:freshID('set'),label:title,minutes,boards:members,order,durations,lastKey:order[0]};
 state.sets.push(p);loadSet(p)
}
function discardBoard(id){
 const origin=originOf(id);
 for(const fav of state.favourites)if(fav.example===id)fav.example=origin;
 delete state.boardLabels[id];delete state.appearances[id];
 if(state.copies[id]){
  delete state.copies[id];delete state.layouts[id];delete D.profiles[id];delete D.thumbs[id]
 }else state.layouts[id]=clone(D.profiles[id].tiles)
}
function removeSavedBoard(){
 if(keys.length<2)return;
 const old=current,p=activeProfile();
 leaveSet();p.boards=p.boards.filter(k=>k!==old);p.order=p.order.filter(k=>k!==old);
 if(!p.order.length)p.order=[p.boards[0]];
 delete p.durations[old];p.lastKey=p.order[0];p.lastIndex=0;
 discardBoard(old);loadSet(p);toast('Dashboard removed from '+p.label)
}
function deleteSet(){
 if(state.sets.length<=1)return;
 const old=activeProfile();leaveSet();state.sets=state.sets.filter(s=>s!==old);
 old.boards.forEach(discardBoard);loadSet(state.sets[0]);toast(old.label+' removed · '+activeProfile().label+' active')
}

const PROFILE_DIALOGS="<dialog class=\"pDialog\" id=\"profileManager\" aria-labelledby=\"setsTitle\">\n <div class=\"pHeading\"><h2 id=\"setsTitle\">Profiles</h2><button class=\"icon\" data-dismiss aria-label=\"Close profiles\">×</button></div>\n <p class=\"pIntro\">Each profile saves its own dashboards, play order and timing. Select one to make it active.</p>\n <div id=\"savedSets\"></div>\n <div class=\"pFoot\"><button id=\"renameSet\">Rename</button><button id=\"cloneSet\">Duplicate</button><button id=\"deleteSet\" class=\"danger\">Delete</button><button id=\"createSet\" class=\"primary\">+ New profile</button></div>\n</dialog>\n<dialog class=\"pDialog\" id=\"exampleShelf\" aria-labelledby=\"examplesTitle\">\n <form id=\"examplesForm\">\n <div class=\"pHeading\"><h2 id=\"examplesTitle\">Dashboard examples</h2><button type=\"button\" class=\"icon\" data-dismiss aria-label=\"Cancel\">×</button></div>\n <p class=\"pIntro\" id=\"exampleIntro\"></p>\n <div id=\"setFields\">\n  <label>Profile name<input id=\"setName\" maxlength=\"32\" autocomplete=\"off\" placeholder=\"e.g. Workshop\"></label>\n  <label>Minutes per dashboard<input id=\"setMinutes\" type=\"number\" min=\"1\" max=\"1440\" value=\"5\" inputmode=\"numeric\"></label>\n </div>\n <div id=\"templateSearch\"><input id=\"exampleQuery\" type=\"search\" placeholder=\"Find an example\" aria-label=\"Search dashboard examples\"><select id=\"exampleGroup\" aria-label=\"Example category\"></select><span id=\"exampleCount\"></span></div>\n <div id=\"newChecks\"></div>\n <div class=\"pFoot\" id=\"createFoot\"><span id=\"newCount\" aria-live=\"polite\"></span><button type=\"button\" class=\"bordered\" data-dismiss>Cancel</button><button class=\"primary\" id=\"saveSet\" type=\"submit\">Create profile</button></div>\n </form>\n</dialog>\n<dialog class=\"pDialog\" id=\"setEdit\" aria-labelledby=\"setEditTitle\">\n <form id=\"setEditForm\"><div class=\"pHeading\"><h2 id=\"setEditTitle\"></h2><button class=\"icon\" type=\"button\" data-dismiss aria-label=\"Cancel\">×</button></div>\n <p id=\"setEditHelp\" class=\"pIntro\"></p>\n <label id=\"editLabel\"><span></span><input maxlength=\"32\" autocomplete=\"off\" id=\"editName\"></label>\n <div class=\"pFoot\"><button type=\"button\" data-dismiss>Cancel</button><button class=\"primary\" id=\"confirmSet\" type=\"submit\">Save</button></div></form>\n</dialog>\n";
let creatingSet=false,creationOrder=[],pendingEdit='',paintLibrary=0;
function syncProfileControls(){
 const p=activeProfile();
 $('profileName').textContent=p.label;
 $('profilePicker').title='Switch or manage profiles · '+p.label;
 $('profilePicker').setAttribute('aria-label','Active profile · '+p.label+' · Switch or manage profiles');
 $('profileCount').textContent=String(keys.length);
 $('profileInfo').textContent=profileSummary(p);
 $('profilesBtn').title='Manage dashboards in '+p.label;
 $('profilesBtn').setAttribute('aria-label',pname(current)+' · Manage dashboards in '+p.label);
 $('editRotation').title='Order and timing for '+p.label;
 $('dashboardCount').textContent=keys.length+' saved';
 $('profilesBtn').querySelector('.localProfiles').textContent='Dashboards · '+keys.length;
 for(const el of $$('#rail [data-profile]')){
  const i=state.order.indexOf(el.dataset.profile);
  el.querySelector('small').textContent=i<0?'–':String(i+1).padStart(2,'0');
  if(i<0)el.querySelector('i').textContent='Paused';
  el.style.order=String(keys.indexOf(el.dataset.profile))
 }
}
function openSetManager(){
 const host=$('savedSets');
 host.replaceChildren();
 for(const p of state.sets){
  const b=document.createElement('button');b.dataset.switchSet=p.id;
  b.setAttribute('aria-pressed',String(p===activeProfile()));
  b.innerHTML='<img alt=""><span><b>'+safe(p.label)+'</b><small>'+safe(profileSummary(p))+'</small><small>'+p.minutes+' min default'+(p.boards.length!==p.order.length?' · '+(p.boards.length-p.order.length)+' paused':'')+'</small></span>'+(p===activeProfile()?'<em>Active</em>':ico('next'));
  const key=p.order[0],img=b.querySelector('img');
  if(!onPi)img.src='data:image/png;base64,'+D.thumbs[key];
  (onPi?hubPreview(key):compose(clone(state.layouts[key]),clone(sheet(key)))).then(frame=>{if(b.isConnected)img.src=frame.toDataURL()}).catch(()=>{img.alt='Preview unavailable'});
  host.append(b)
 }
 $('deleteSet').hidden=state.sets.length===1;
 $('profileManager').showModal()
}
function editName(kind){
 pendingEdit=kind;
 const group=kind.endsWith('Set'),remove=kind.startsWith('delete'),copy=kind.startsWith('clone'),p=activeProfile();
 const title=group?p.label:pname(current),subject=group?'profile':'dashboard';
 const list=group?state.sets.map(s=>s.label):keys.map(pname);
 $('setEditTitle').textContent=(remove?'Delete':copy?'Duplicate':'Rename')+' '+subject;
 $('setEditHelp').textContent=remove?(group?'Delete “'+title+'” and all '+p.boards.length+' dashboards saved in it? This cannot be undone.':'Remove “'+title+'” from '+p.label+'? The original example stays available. This cannot be undone.'):copy?(group?'Copy the dashboards, styles and timing in '+title+'. Edits to either profile will stay separate.':'Add an independent copy of '+title+' to '+p.label+'.'):'Give '+title+' a new name.';
 $('editLabel').hidden=remove;
 $('editLabel').querySelector('span').textContent=group?'Profile name':'Dashboard name';
 const n=$('editName');n.required=!remove;n.disabled=remove;n.maxLength=group?32:40;n.setCustomValidity('');
 n.value=copy?uniqueLabel(title.slice(0,23)+' copy',list):title;
 $('confirmSet').textContent=remove?'Delete '+subject:copy?'Create copy':'Save name';
 $('confirmSet').classList.toggle('remove',remove);
 $('setEdit').showModal();if(!remove)n.select()
}
function commitName(e){
 e.preventDefault();
 const kind=pendingEdit,p=activeProfile(),n=$('editName'),label=n.value.trim(),group=kind.endsWith('Set');
 const taken=group?state.sets.filter(q=>q!==p||kind==='cloneSet').map(q=>q.label):keys.filter(k=>k!==current||kind==='cloneBoard').map(pname);
 if(!kind.startsWith('delete')&&(!label||taken.some(x=>caseSort(x)===caseSort(label)))){
  n.setCustomValidity('Choose a unique name.');n.reportValidity();return
 }
 $('setEdit').close();$('profileManager').close();$('profileDialog').close();
 if(kind==='cloneSet')return newSet(label,p.minutes,p.boards,true);
 if(kind==='deleteSet')return deleteSet();
 if(kind==='deleteBoard')return removeSavedBoard();
 if(kind==='cloneBoard')return addSavedBoard(current,true,label);
 if(group)p.label=label;else state.boardLabels[current]=label;
 save();rail();render();toast(group?'Profile renamed':'Dashboard renamed')
}
function filterExamples(){
 const group=genres[$('exampleGroup').value],q=caseSort($('exampleQuery').value.trim());let count=0;
 for(const card of $$('#newChecks [data-source]')){
  const k=card.dataset.source;
  card.hidden=!!(group&&!group.split(' ').includes(k))||!caseSort(card.textContent).includes(q);
  if(!card.hidden)count++
 }
 $('exampleCount').textContent=count+' of '+originalKeys.length;
 $('noExamples').hidden=!!count;$('newChecks').scrollTop=0
}
function previewSetCount(){
 const count=creationOrder.length;
 $('newCount').textContent=count?count+' selected · '+(count===1?'Fixed display':(minuteOK($('setMinutes').valueAsNumber)?count*$('setMinutes').valueAsNumber+' min loop':'Set minutes')):'Choose at least one example';
 $('saveSet').disabled=!count;
 for(const el of $$('#newChecks input')){
  const i=creationOrder.indexOf(el.value);
  el.closest('label').querySelector('em').textContent=i<0?'Select':'#'+(i+1)
 }
}
async function browseExamples(create=false,query=''){
 if(preview)togglePreview('edit');
 $('profileManager').close();$('profileDialog').close();$('projectBox').close();
 creatingSet=create;creationOrder=[];const token=++paintLibrary;
 const p=activeProfile(),host=$('newChecks');
 $('exampleShelf').classList.toggle('creating',create);
 $('examplesTitle').textContent=create?'New profile':'Dashboard examples';
 $('exampleIntro').textContent=create?'Pick examples in play order. You can change the order and timing later.':'Add an editable copy to '+p.label+'. Your copy joins its rotation. The examples stay unchanged.';
 $('setFields').hidden=$('createFoot').hidden=!create;
 $('setName').required=$('setMinutes').required=create;
 $('setName').disabled=$('setMinutes').disabled=!create;
 $('setName').value='';$('setName').setCustomValidity('');$('setMinutes').value=5;
 $('exampleGroup').replaceChildren(...Object.keys(genres).map(g=>new Option(g==='All'?'All categories':g,g)));
 $('exampleQuery').value=query;
 host.innerHTML=originalKeys.map(k=>{
  const board=D.profiles[k],txt=safe(board.label);
  return '<'+(create?'label':'button type="button" data-add-example="'+k+'"')+' class="sourceCard" data-source="'+k+'">'+
   '<img alt="" src="data:image/png;base64,'+D.thumbs[k]+'"><span class="exampleTitle">'+(create?'<input type="checkbox" value="'+k+'">':'')+'<strong>'+txt+'</strong><em>'+(create?'Select':'+ Add')+'</em></span>'+
   '<span class="exampleDesc">'+safe(board.description||'')+'</span><small>'+board.tiles.length+' tiles · '+safe(getTheme(k).name)+' style</small></'+(create?'label':'button')+'>'
 }).join('')+'<p hidden id="noExamples">No examples match. Try a different name or category.</p>';
 filterExamples();previewSetCount();$('exampleShelf').showModal();host.scrollTop=0;
 if(create&&innerWidth>700)$('setName').focus();
 for(const key of originalKeys){
  if(token!==paintLibrary||!$('exampleShelf').open)break;
  const canvas=await compose(clone(D.profiles[key].tiles),{base:clone(getTheme(key).style),parts:{}});
  if(token!==paintLibrary||!$('exampleShelf').open)break;
  host.querySelector('[data-source="'+key+'"] img').src=canvas.toDataURL()
 }
}
function startProfileUI(){
 hydrateProfiles();
 document.body.insertAdjacentHTML('beforeend',PROFILE_DIALOGS);
 const top=$('profileTop'),side=$('sideBottom'),mobile=document.createElement('div');mobile.id='profileMobile';
 document.querySelector('#workSurface .tools').before(mobile);
 const controls=document.createElement('div');controls.id='profileControls';
 controls.innerHTML='<button id="profilePicker" aria-haspopup="dialog"><span><small>Active profile</small><strong id="profileName"></strong></span>'+ico('down')+'</button><button id="newSetShortcut" class="bordered" title="New profile" aria-label="New profile">'+ico('plus')+'</button>';
 const marker=document.createElement('div');marker.id='listHeading';marker.innerHTML='<strong>Dashboards</strong><small id="dashboardCount"></small><span id="profileCount" hidden></span>';
 top.prepend(controls);top.append(marker);
 const add=document.createElement('button');add.id='addDashboard';add.className='bordered';add.innerHTML=ico('plus')+'<span>Add dashboard<small>'+originalKeys.length+' examples</small></span>';add.title='Browse '+originalKeys.length+' dashboard examples';
 const rotation=side.querySelector('[data-act=rotation]');rotation.id='editRotation';
 rotation.innerHTML=ico('repeat')+'<span>Order &amp; timing</span>';
 rotation.setAttribute('aria-label','Edit profile order and timing');
 side.prepend(add);
 const info=document.createElement('small');info.id='profileInfo';controls.querySelector('#profilePicker span').append(info);
 const small=matchMedia('(max-width:960px)');
 function arrange(){
  if(small.matches){mobile.append(controls,add,rotation)}
  else{top.prepend(controls);side.prepend(add,rotation)}
 }
 small.addEventListener('change',arrange);arrange();
 $('profilesBtn').querySelector('.localProfiles').textContent='Dashboards';
 $('mobileRotation').hidden=true;
 $('newSetShortcut').insertAdjacentHTML('beforeend','<span>New</span>');
 $('profilePicker').onclick=openSetManager;
 $('newSetShortcut').onclick=$('createSet').onclick=()=>browseExamples(true);
 $('addDashboard').onclick=()=>browseExamples(false);
 $('savedSets').onclick=e=>{
  const btn=e.target.closest('[data-switch-set]');if(!btn)return;
  const p=state.sets.find(s=>s.id===btn.dataset.switchSet);$('profileManager').close();
  if(p!==activeProfile()){syncSet();loadSet(p)}
 };
 $('newChecks').onchange=e=>{
  const el=e.target;if(!el.matches('input'))return;
  if(el.checked)creationOrder.push(el.value);else creationOrder=creationOrder.filter(k=>k!==el.value);
  previewSetCount()
 };
 $('newChecks').onclick=e=>{
  const a=e.target.closest('[data-add-example]');if(!a)return;
  $('exampleShelf').close();addSavedBoard(a.dataset.addExample)
 };
 $('setMinutes').oninput=previewSetCount;
 $('exampleQuery').oninput=$('exampleGroup').onchange=filterExamples;
 $('setName').oninput=$('editName').oninput=e=>e.target.setCustomValidity('');
 $('examplesForm').onsubmit=e=>{
  e.preventDefault();if(!creatingSet||!creationOrder.length)return;
  const n=$('setName'),label=n.value.trim();
  if(!label||state.sets.some(s=>caseSort(s.label)===caseSort(label))){n.setCustomValidity('Choose a unique profile name.');n.reportValidity();return}
  $('exampleShelf').close();newSet(label,$('setMinutes').valueAsNumber,creationOrder)
 };
 for(const b of $$('[data-dismiss]'))b.onclick=()=>b.closest('dialog').close();
 const management=document.createElement('div');management.id='boardManage';
 management.innerHTML='<span id="manageName"></span><button id="renameBoard">Rename</button><button id="cloneBoard">Duplicate</button><button class="danger" id="deleteBoard">Remove</button><button class="primary" id="moreExamples">+ Add dashboard</button>';
 $('genreBar').before(management);
 for(const kind of ['renameSet','cloneSet','deleteSet','renameBoard','cloneBoard','deleteBoard'])$(kind).onclick=()=>editName(kind);
 $('moreExamples').onclick=()=>browseExamples(false);
 $('setEditForm').onsubmit=commitName;
 const listSaved=$('profilesBtn').onclick;
 $('profilesBtn').onclick=()=>{
  $('manageName').textContent=pname(current);$('deleteBoard').hidden=keys.length<=1;
  $('profileTitle').textContent='Dashboards in '+activeProfile().label;listSaved()
 };
 $('newProfile').hidden=true;
 $('projectBox').querySelector('small').textContent='Includes all profiles, their dashboards and timing, shared settings and example data.';
 $('projectBtn').setAttribute('aria-label','Project files');
 $('projectBox').querySelector('#saveProject').insertAdjacentHTML('beforebegin','<button class="bordered" id="projectProfiles">Manage profiles</button>');
 $('projectProfiles').onclick=()=>{$('projectBox').close();openSetManager()};
 $('allNotice').title='Applies to all profiles';
 $('globalNote').textContent='These settings apply across all profiles. Each dashboard keeps its layout and style.';
 $('displayBtn').title='Global settings for all profiles';
 document.querySelector('#ctrl [data-act=example]').lastChild.textContent='Tile ideas';
 syncProfileControls()
}

/* HUB JS */
deskMount();startProfileUI();mountHub();

readyFonts.then(()=>{rail();render();$('rail').onscroll();minuteChange();if(state.displayAll.autoPlay)startPlay(false)});

})(document.currentScript.textContent).catch(err=>{
 const message=document.createElement('p');message.style.cssText='padding:2rem;background:white;color:#833b24';message.textContent='Paperboard could not load. '+err.message;document.body.replaceChildren(message);
 console.error(err)
});
