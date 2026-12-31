package com.github.tvbox.osc.mobile.plugins.manager

import android.app.Application
import androidx.test.platform.app.InstrumentationRegistry
import com.undcover.freedom.pyramid.PythonLoader
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Exercise the real app bootstrap, Python extensions and Chaquopy JNI on Android, without a site. */
class PythonRuntimeTest {
    @Test fun python311LoadsNativeModulesAndRoundTripsUnicode() {
        val app = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext as Application
        PythonLoader.getInstance().setApplication(app)
        val report = RuntimeSelfCheck.pythonReport()
        assertTrue(report, report.contains("Python 3.11.17"))
        for (module in listOf("lxml.etree", "ujson", "Crypto.Protocol.DH")) {
            assertTrue(report, report.contains("import $module ok"))
        }
        val python = Class.forName("com.chaquo.python.Python")
        val instance = python.getMethod("getInstance").invoke(null)
        val ujson = python.getMethod("getModule", String::class.java).invoke(instance, "ujson")
        val call = ujson.javaClass.getMethod("callAttr", String::class.java, Array<Any>::class.java)
        val text = "Kino 中文"
        val encoded = call.invoke(ujson, "dumps", arrayOf<Any>(text))
        assertEquals(text, call.invoke(ujson, "loads", arrayOf<Any>(encoded)).toString())
    }

    @Test fun xmlXPathHtmlCssAndXsltProcessUnicodeDocuments() {
        val app = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext as Application
        PythonLoader.getInstance().setApplication(app)
        val python = Class.forName("com.chaquo.python.Python")
        val instance = python.getMethod("getInstance").invoke(null)
        val builtins = python.getMethod("getModule", String::class.java).invoke(instance, "builtins")
        val call = builtins.javaClass.getMethod("callAttr", String::class.java, Array<Any>::class.java)
        val globals = call.invoke(builtins, "dict", emptyArray<Any>())
        val script = """
            from lxml import etree, html
            from pyquery import PyQuery

            xml = etree.fromstring(
                '<catalog><item kind="精选"><title>中文条目</title></item>'
                '<item kind="普通"><title>其他</title></item></catalog>'.encode('utf-8')
            )
            assert xml.xpath('count(/catalog/item)') == 2.0, 'XML item count'
            assert xml.xpath("/catalog/item[@kind='精选']/title/text()") == ['中文条目'], 'Unicode XPath'

            document = html.fromstring(
                '<html><body><h1>中文目录</h1><ul id="entries">'
                '<li class="entry" data-kind="精选">中文条目'
                '<li class="entry" data-kind="普通">其他</ul></body></html>'
            )
            assert document.xpath('string(//h1)') == '中文目录', 'HTML Unicode text'
            assert len(document.xpath('//li')) == 2, 'HTML unclosed li parsing'
            selected = PyQuery(document)("#entries > li.entry[data-kind='精选']")
            assert len(selected) == 1, 'CSS selection count'
            assert selected.text() == '中文条目', 'CSS Unicode text'

            stylesheet = etree.XML('''
                <xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
                                xmlns:str="http://exslt.org/strings" exclude-result-prefixes="str">
                    <xsl:template match="/">
                        <result count="{count(/catalog/item)}" tokens="{count(str:tokenize('中文,条目', ','))}">
                            <xsl:for-each select="/catalog/item[@kind='精选']">
                                <entry><xsl:value-of select="title"/></entry>
                            </xsl:for-each>
                        </result>
                    </xsl:template>
                </xsl:stylesheet>
            '''.encode('utf-8'))
            result = etree.XSLT(stylesheet)(xml)
            assert result.xpath('string(/result/@count)') == '2', 'XSLT item count'
            assert result.xpath('/result/entry/text()') == ['中文条目'], 'XSLT Unicode output'
            assert result.xpath('string(/result/@tokens)') == '2', 'EXSLT string tokens'
        """.trimIndent()
        call.invoke(builtins, "exec", arrayOf<Any>(script, globals))
    }
}
