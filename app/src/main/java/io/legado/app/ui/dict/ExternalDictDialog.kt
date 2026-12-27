package io.legado.app.ui.dict

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import androidx.recyclerview.widget.LinearLayoutManager
import io.legado.app.R
import io.legado.app.base.BaseDialogFragment
import io.legado.app.base.adapter.ItemViewHolder
import io.legado.app.base.adapter.RecyclerAdapter
import io.legado.app.constant.AppLog
import io.legado.app.databinding.DialogRecyclerViewBinding
import io.legado.app.databinding.ItemExternalDictBinding
import io.legado.app.utils.gone
import io.legado.app.utils.setLayout
import io.legado.app.utils.toastOnUi
import io.legado.app.utils.viewbindingdelegate.viewBinding
import io.legado.app.utils.visible

/**
 * 「应用辞典」弹窗：列出设备上声明支持 ColorDict/GoldenDict 查词协议的辞典应用。
 * 选中后带着选区几何参数启动对应应用，由它自行把半屏窗口放在不遮挡选区的另一侧。
 */
class ExternalDictDialog : BaseDialogFragment(R.layout.dialog_recycler_view) {

    private val binding by viewBinding(DialogRecyclerViewBinding::bind)

    override fun onStart() {
        super.onStart()
        setLayout(0.9f, 0.7f)
    }

    override fun onFragmentCreated(view: View, savedInstanceState: Bundle?) {
        val word = arguments?.getString(ARG_WORD).orEmpty()
        val geometry = arguments?.let { args ->
            if (args.containsKey(ARG_GRAVITY)) {
                ColorDictGeometry(
                    gravity = args.getInt(ARG_GRAVITY),
                    height = args.getInt(ARG_HEIGHT),
                    width = args.getInt(ARG_WIDTH),
                )
            } else {
                null
            }
        }
        val apps = ColorDictProtocol.queryApps(requireContext())
        if (apps.isEmpty()) {
            context?.toastOnUi(R.string.external_dict_empty)
            dismiss()
            return
        }
        binding.toolBar.setTitle(R.string.external_dict)
        binding.toolBar.setNavigationIcon(null)
        val adapter = AppAdapter(requireContext(), apps) { app ->
            val intent = ColorDictProtocol.buildSearchIntent(app, word, geometry)
            runCatching {
                startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            }.onFailure { error ->
                AppLog.put("启动外部辞典失败\n${error.localizedMessage}", error, true)
                context?.toastOnUi(
                    error.localizedMessage ?: getString(R.string.external_dict_empty)
                )
            }
            dismiss()
        }
        binding.recyclerView.layoutManager = LinearLayoutManager(requireContext())
        binding.recyclerView.adapter = adapter
        adapter.setItems(apps)
    }

    companion object {
        private const val ARG_WORD = "word"
        private const val ARG_GRAVITY = "gravity"
        private const val ARG_HEIGHT = "height"
        private const val ARG_WIDTH = "width"

        fun newInstance(word: String, geometry: ColorDictGeometry?): ExternalDictDialog =
            ExternalDictDialog().apply {
                arguments = Bundle().apply {
                    putString(ARG_WORD, word)
                    if (geometry != null) {
                        putInt(ARG_GRAVITY, geometry.gravity)
                        putInt(ARG_HEIGHT, geometry.height)
                        putInt(ARG_WIDTH, geometry.width)
                    }
                }
            }
    }

    private class AppAdapter(
        context: Context,
        private val apps: List<ColorDictApp>,
        private val onClick: (ColorDictApp) -> Unit,
    ) : RecyclerAdapter<ColorDictApp, ItemExternalDictBinding>(context) {

        override fun getViewBinding(parent: ViewGroup): ItemExternalDictBinding {
            return ItemExternalDictBinding.inflate(inflater, parent, false)
        }

        override fun convert(
            holder: ItemViewHolder,
            binding: ItemExternalDictBinding,
            item: ColorDictApp,
            payloads: MutableList<Any>,
        ) {
            binding.tvLabel.text = item.label
            if (item.icon != null) {
                binding.ivIcon.setImageDrawable(item.icon)
                binding.ivIcon.visible()
            } else {
                binding.ivIcon.gone()
            }
        }

        override fun registerListener(holder: ItemViewHolder, binding: ItemExternalDictBinding) {
            holder.itemView.setOnClickListener {
                getItem(holder.layoutPosition)?.let(onClick)
            }
        }
    }
}
